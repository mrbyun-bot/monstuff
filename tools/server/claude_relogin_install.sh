#!/bin/bash
# 서버 클로드 로그인 갱신 페이지 + 6시간마다 만료 감시 설치 (몇 번 다시 실행해도 안전)
# 실행: curl -fsSL https://raw.githubusercontent.com/mrbyun-bot/monstuff/main/tools/server/claude_relogin_install.sh | bash
set -e
U=$(whoami); D=/opt/claude-relogin; SRC=https://raw.githubusercontent.com/mrbyun-bot/monstuff/main/tools/server
DOMAIN=holdemhub.kr
sudo mkdir -p $D && sudo chown "$U" $D
curl -fsSL $SRC/claude_relogin.py -o $D/claude_relogin.py
curl -fsSL $SRC/claude_check.py -o $D/claude_check.py
[ -s $D/token ] || (umask 077; head -c 24 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 32 > $D/token)
chmod 600 $D/token
echo "https://$DOMAIN/claude-relogin/$(cat $D/token)/" > $D/url; chmod 600 $D/url
# 이 사용자가 원격 서비스 재시작만 비밀번호 없이 할 수 있게
echo "$U ALL=(root) NOPASSWD: /usr/bin/systemctl restart claude-remote, /bin/systemctl restart claude-remote" | sudo tee /etc/sudoers.d/claude-relogin >/dev/null
sudo chmod 440 /etc/sudoers.d/claude-relogin && sudo visudo -cf /etc/sudoers.d/claude-relogin >/dev/null
sudo tee /etc/systemd/system/claude-relogin.service >/dev/null <<UNIT
[Unit]
Description=서버 클로드 로그인 갱신 페이지
After=network.target
[Service]
User=$U
Environment=HOME=/home/$U
ExecStart=/usr/bin/python3 $D/claude_relogin.py
Restart=always
MemoryMax=300M
[Install]
WantedBy=multi-user.target
UNIT
sudo tee /etc/systemd/system/claude-check.service >/dev/null <<UNIT
[Unit]
Description=서버 클로드 로그인 만료 감시
[Service]
Type=oneshot
User=$U
Environment=HOME=/home/$U
ExecStart=/usr/bin/python3 $D/claude_check.py
UNIT
sudo tee /etc/systemd/system/claude-check.timer >/dev/null <<UNIT
[Unit]
Description=6시간마다 서버 클로드 로그인 확인
[Timer]
OnBootSec=10min
OnUnitActiveSec=6h
Persistent=true
[Install]
WantedBy=timers.target
UNIT
sudo systemctl daemon-reload
sudo systemctl enable --now claude-relogin.service claude-check.timer >/dev/null
sudo systemctl restart claude-relogin.service
# nginx: holdemhub.kr 의 https 블록에 경로 하나만 추가 (실패하면 원래대로 되돌림)
sudo tee /etc/nginx/snippets/claude-relogin.conf >/dev/null <<'NG'
location /claude-relogin/ {
    proxy_pass http://127.0.0.1:8095;
    proxy_read_timeout 180s;
    proxy_set_header Host $host;
    add_header X-Robots-Tag "noindex" always;
    add_header Referrer-Policy "no-referrer" always;
}
NG
F=$(sudo grep -rlE "server_name[^;]*\b$DOMAIN\b" /etc/nginx/sites-enabled /etc/nginx/conf.d 2>/dev/null | head -1)
if [ -n "$F" ] && ! sudo grep -q "snippets/claude-relogin.conf" "$F"; then
  sudo cp "$F" "$F.bak-claude-relogin"
  sudo python3 - "$F" "$DOMAIN" <<'PY'
import re,sys
f,dom=sys.argv[1],sys.argv[2]; s=open(f).read()
# listen 443 이 들어 있는 server 블록 안의 server_name 줄 뒤에 include 를 넣는다
out=[];i=0;done=False
for m in re.finditer(r"server\s*\{",s):
    pass
blocks=[m.start() for m in re.finditer(r"server\s*\{",s)]+[len(s)]
res=s
for a,b in zip(blocks,blocks[1:]):
    blk=s[a:b]
    if "443" in blk and re.search(r"server_name[^;]*\b"+re.escape(dom)+r"\b",blk) and not done:
        nb=re.sub(r"(server_name[^;]*;)",r"\1\n    include /etc/nginx/snippets/claude-relogin.conf;",blk,count=1)
        res=s[:a]+nb+s[b:]; done=True; break
if not done: sys.exit(3)
open(f,"w").write(res)
PY
  if ! sudo nginx -t >/dev/null 2>&1; then sudo cp "$F.bak-claude-relogin" "$F"; echo "nginx 설정 실패 → 원래대로 되돌림"; exit 1; fi
  sudo systemctl reload nginx
fi
sleep 2
curl -s -o /dev/null -w "페이지 응답: %{http_code}\n" "$(cat $D/url)"
echo "갱신 페이지 주소:"; cat $D/url
