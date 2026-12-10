#!/usr/bin/env python3
"""6시간마다: 서버 클로드 로그인이 살아 있는지 시험하고, 만료되면 텔레그램으로 갱신 링크를 보낸다(12시간에 한 번만)."""
import json, os, re, subprocess, time, urllib.parse, urllib.request
HOME = os.path.expanduser("~")
ENV = dict(os.environ, PATH=f"{HOME}/.local/bin:{HOME}/.npm-global/bin:/usr/local/bin:/usr/bin:/bin")
STATE = "/opt/claude-relogin/last_alert"
URL = open("/opt/claude-relogin/url").read().strip()

def ok():
    try:
        p = subprocess.run(["claude", "-p", "reply only: OK"], cwd="/tmp", env=ENV, capture_output=True, text=True, timeout=120)
        return "OK" in p.stdout, (p.stdout + p.stderr)[-200:]
    except Exception as e:
        return False, str(e)

def telegram():
    tok = chat = None
    for f in ["/opt/holdemhub/.env", "/opt/claude-relogin/telegram.env", f"{HOME}/foresttrip/.env", f"{HOME}/nba/.env"]:
        try: txt = open(f).read()
        except Exception: continue
        for line in txt.splitlines():
            m = re.match(r"^\s*(?:export\s+)?([A-Z_]*TELEGRAM[A-Z_]*|TG_[A-Z_]+)\s*=\s*['\"]?([^'\"\s]+)", line)
            if not m: continue
            k, v = m.groups()
            if "TOKEN" in k and not tok: tok = v
            if "CHAT" in k and not chat: chat = v
        if tok and chat: break
    return tok, chat

good, msg = ok()
print("정상" if good else "만료/오류: " + msg)
if not good:
    last = float(open(STATE).read()) if os.path.exists(STATE) else 0
    if time.time() - last > 12 * 3600:
        tok, chat = telegram()
        if tok and chat:
            text = f"⚠️ 서버(mr-b) 클로드 코드 로그인이 만료됐어요.\n아래에서 버튼 한 번 → 승인 → 코드 붙여 넣기로 갱신하세요.\n{URL}"
            data = urllib.parse.urlencode({"chat_id": chat, "text": text, "disable_web_page_preview": "true"}).encode()
            try:
                urllib.request.urlopen(f"https://api.telegram.org/bot{tok}/sendMessage", data, timeout=20)
                open(STATE, "w").write(str(time.time())); print("텔레그램 알림 보냄")
            except Exception as e:
                print("텔레그램 실패:", e)
        else:
            print("텔레그램 설정을 찾지 못함")
