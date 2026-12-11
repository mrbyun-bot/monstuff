#!/usr/bin/env python3
"""서버 클로드 코드 로그인 갱신 페이지 (표준 라이브러리만 사용).

  GET  /claude-relogin/<토큰>/          상태 + 버튼 화면
  POST /claude-relogin/<토큰>/start     로그인 시작 → 승인 주소 반환
  POST /claude-relogin/<토큰>/code      승인 코드 전달 → 원격 서비스 재시작 → 시험
  GET  /claude-relogin/<토큰>/status    지금 로그인이 살아 있는지 시험

승인 버튼과 코드는 사람이 직접 누르고 붙여 넣는다. 이 프로그램은 그 사이 일만 자동으로 한다.
토큰은 /opt/claude-relogin/token 에만 있다.
"""
import json, os, pty, re, select, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOME = os.path.expanduser("~")
TOKEN = open("/opt/claude-relogin/token").read().strip()
PORT = int(os.environ.get("PORT", "8095"))
ENV = dict(os.environ, BROWSER="true", PATH=f"{HOME}/.local/bin:{HOME}/.npm-global/bin:/usr/local/bin:/usr/bin:/bin")
lock = threading.Lock()
login = {"pid": None, "fd": None, "url": None, "out": "", "t": 0}

def test_claude():
    try:
        p = subprocess.run(["claude", "-p", "reply only: OK"], cwd="/tmp", env=ENV, capture_output=True, text=True, timeout=90)
        out = (p.stdout + p.stderr).strip()
        return ("OK" in p.stdout), out[-300:]
    except Exception as e:
        return False, str(e)[:300]

def read_more(fd, secs):
    end, buf = time.time() + secs, ""
    while time.time() < end:
        r, _, _ = select.select([fd], [], [], 0.3)
        if r:
            try:
                d = os.read(fd, 4096).decode("utf-8", "replace")
            except OSError:
                break
            if not d:
                break
            buf += d
    return buf

def stop_login():
    if login["pid"]:
        try: os.kill(login["pid"], 9); os.waitpid(login["pid"], 0)
        except Exception: pass
    if login["fd"]:
        try: os.close(login["fd"])
        except Exception: pass
    login.update(pid=None, fd=None, url=None, out="")

def start_login():
    stop_login()
    pid, fd = pty.fork()
    if pid == 0:
        os.chdir(HOME)
        os.execvpe("claude", ["claude", "auth", "login"], ENV)
    try:  # 줄바꿈 없이 주소가 한 줄로 나오도록 터미널 폭을 넓힌다
        import fcntl, struct, termios
        fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", 50, 1000, 0, 0))
    except Exception:
        pass
    login.update(pid=pid, fd=fd, t=time.time())
    out = read_more(fd, 12)
    clean = re.sub(r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)", "", out)      # 링크 표시(OSC) 제거
    clean = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", clean).replace("\r", "")
    m = re.search(r"https://claude\.(?:com|ai)/cai/oauth/authorize\?[A-Za-z0-9%&=_.+~:/-]+", clean)
    login["out"] = clean
    login["url"] = m.group(0) if m else None
    return login["url"], clean[-400:]

def send_code(code):
    if not login["fd"]:
        return False, "로그인을 먼저 시작해 주세요"
    if time.time() - login["t"] > 900:
        stop_login(); return False, "15분이 지나 만료됐어요. 다시 시작해 주세요"
    os.write(login["fd"], (code.strip() + "\r").encode())
    out = read_more(login["fd"], 15)
    ok = "success" in out.lower()
    stop_login()
    if not ok:
        return False, "코드가 맞지 않거나 만료됐어요. 다시 시작해 주세요\n" + out[-300:]
    subprocess.run(["sudo", "-n", "systemctl", "restart", "claude-remote"], capture_output=True, timeout=60)
    time.sleep(6)
    good, msg = test_claude()
    return good, ("로그인 갱신 완료. 원격 서비스 재시작, 시험 응답 OK" if good else "로그인은 됐지만 시험이 실패했어요: " + msg)

PAGE = r"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>서버 클로드 로그인 갱신</title><meta name="robots" content="noindex">
<style>body{margin:0;background:#141110;color:#efe9e2;font:16px/1.6 -apple-system,'Apple SD Gothic Neo',sans-serif;word-break:keep-all}
main{max-width:560px;margin:0 auto;padding:28px 18px}h1{font-size:24px;margin:0 0 6px}p{color:#bdb3a8}
.card{background:#1f1a17;border:1px solid #3a302a;border-radius:16px;padding:18px;margin-top:16px}
button,a.btn{display:block;width:100%;min-height:52px;border:0;border-radius:14px;font:inherit;font-weight:700;font-size:17px;background:#c9973a;color:#1b1209;text-align:center;text-decoration:none;line-height:52px;margin-top:10px;cursor:pointer}
a.btn{background:#2f8f5b;color:#fff}input{width:100%;box-sizing:border-box;min-height:52px;border-radius:12px;border:1px solid #4a3d34;background:#0f0d0c;color:#fff;font-size:16px;padding:0 12px;margin-top:10px}
.st{font-weight:700}.ok{color:#5fd08c}.bad{color:#ff7a6b}.hide{display:none}small{color:#8e857b}</style></head><body><main>
<h1>서버 클로드 로그인 갱신</h1><p>서버(mr-b)의 클로드 코드 로그인이 만료됐을 때 여기서 다시 연결합니다.</p>
<div class="card"><div>지금 상태: <span id="st" class="st">확인 중…</span></div><small id="stm"></small>
<button id="b1">1. 로그인 갱신 시작</button></div>
<div id="s2" class="card hide"><b>2. 승인하기</b><p>아래 버튼으로 Claude 화면을 열고 <b>승인</b>을 누른 뒤, 나온 코드를 복사하세요.</p><a id="ap" class="btn" target="_blank" rel="noopener">Claude 승인 화면 열기</a>
<b style="display:block;margin-top:18px">3. 코드 붙여 넣기</b><input id="code" placeholder="승인 후 나온 코드" autocomplete="off"><button id="b3">완료</button></div>
<div id="res" class="card hide"></div></main>
<script>
const base=location.pathname.replace(/\/$/,'');const $=i=>document.getElementById(i);
async function post(p,body){const r=await fetch(base+p,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body||{})});return r.json()}
async function chk(){$('st').textContent='확인 중…';try{const j=await (await fetch(base+'/status')).json();$('st').textContent=j.ok?'정상':'만료됨';$('st').className='st '+(j.ok?'ok':'bad');$('stm').textContent=j.ok?'':j.msg}catch(e){$('st').textContent='확인 실패'}}
$('b1').onclick=async()=>{$('b1').textContent='시작하는 중…';$('b1').disabled=true;const j=await post('/start');$('b1').disabled=false;$('b1').textContent='1. 로그인 갱신 다시 시작';
 if(j.url){$('ap').href=j.url;$('s2').classList.remove('hide');$('res').classList.add('hide')}else{$('res').classList.remove('hide');$('res').textContent='승인 주소를 받지 못했어요: '+(j.msg||'')}};
$('b3').onclick=async()=>{const c=$('code').value.trim();if(!c)return;$('b3').textContent='연결하는 중… (30초쯤)';$('b3').disabled=true;const j=await post('/code',{code:c});$('b3').disabled=false;$('b3').textContent='완료';
 $('res').classList.remove('hide');$('res').innerHTML='';const s=document.createElement('div');s.className='st '+(j.ok?'ok':'bad');s.textContent=j.msg;$('res').appendChild(s);if(j.ok){$('s2').classList.add('hide');$('code').value=''}chk()};
chk();
</script></body></html>"""

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def ok_path(self):
        parts = [p for p in self.path.split("?")[0].split("/") if p]
        if len(parts) >= 2 and parts[0] == "claude-relogin" and parts[1] == TOKEN:
            return "/" + "/".join(parts[2:])
        return None
    def send(self, code, body, ctype="application/json; charset=utf-8"):
        b = body.encode() if isinstance(body, str) else body
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Cache-Control", "no-store"); self.send_header("Referrer-Policy", "no-referrer"); self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        p = self.ok_path()
        if p is None: return self.send(404, "{}")
        if p in ("/", ""): return self.send(200, PAGE, "text/html; charset=utf-8")
        if p == "/status":
            ok, msg = test_claude(); return self.send(200, json.dumps({"ok": ok, "msg": "" if ok else msg}, ensure_ascii=False))
        self.send(404, "{}")
    def do_POST(self):
        p = self.ok_path()
        if p is None: return self.send(404, "{}")
        n = int(self.headers.get("Content-Length") or 0)
        try: body = json.loads(self.rfile.read(min(n, 4000)) or b"{}")
        except Exception: body = {}
        with lock:
            if p == "/start":
                url, out = start_login()
                return self.send(200, json.dumps({"url": url, "msg": "" if url else out}, ensure_ascii=False))
            if p == "/code":
                ok, msg = send_code(str(body.get("code", ""))[:500])
                return self.send(200, json.dumps({"ok": ok, "msg": msg}, ensure_ascii=False))
        self.send(404, "{}")

if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
