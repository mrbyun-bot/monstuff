#!/bin/bash
# 작업 상황판 기록 장치 설치 (맥북·서버 공용). 두 번 실행합니다.
#  1회차: 이 컴퓨터 전용 열쇠를 만들고 공개키를 보여 줌 → GitHub status 저장소에 등록
#  2회차: ~/status 받아 오기, ~/.claude/CLAUDE.md 에 규칙, 세션 끝날 때 자동 올리기 장치 설치
# 사용: bash status_client_install.sh <기기이름: mac|server|win>
set -e
DEV="${1:-$(hostname -s)}"
SRC=https://raw.githubusercontent.com/mrbyun-bot/monstuff/main/tools/server
K=~/.ssh/status_deploy
mkdir -p ~/.ssh ~/.claude && chmod 700 ~/.ssh
[ -f $K ] || ssh-keygen -q -t ed25519 -N "" -C "status-$DEV" -f $K
grep -q "Host github-status" ~/.ssh/config 2>/dev/null || printf '\nHost github-status\n  HostName github.com\n  User git\n  IdentityFile %s\n  IdentitiesOnly yes\n' "$K" >> ~/.ssh/config
chmod 600 ~/.ssh/config
ssh-keyscan -t ed25519 github.com 2>/dev/null >> ~/.ssh/known_hosts; sort -u ~/.ssh/known_hosts -o ~/.ssh/known_hosts
if ! git ls-remote git@github-status:mrbyun-bot/status.git >/dev/null 2>&1; then
  echo "STATUS_KEY_NEEDED"; echo "STATUS_PUBKEY: $(cat $K.pub)"; exit 0
fi
if [ -d ~/status/.git ]; then git -C ~/status pull -q --rebase || true; else git clone -q git@github-status:mrbyun-bot/status.git ~/status; fi
git -C ~/status config user.name "status-$DEV"; git -C ~/status config user.email "mrbyun-bot@users.noreply.github.com"
# 규칙: 표시 사이만 바꿔 넣기 (여러 번 실행해도 한 번만)
RULE=$(curl -fsSL $SRC/status_rule.md)
F=~/.claude/CLAUDE.md; touch $F
python3 - "$F" "$DEV" <<PY
import sys,re
f,dev=sys.argv[1],sys.argv[2]; s=open(f).read()
rule='''$RULE'''.replace("이 컴퓨터가 맥북이면 \`mac\`, holdemhub 서버면 \`server\`, 윈도우면 \`win\`.","이 컴퓨터는 \`"+dev+"\` 이다.")
s=re.sub(r"<!-- status-rule:start -->.*?<!-- status-rule:end -->\n?","",s,flags=re.S).rstrip()
open(f,"w").write((s+"\n\n" if s else "")+rule+"\n")
PY
# 세션 끝날 때 자동 올리기
cat > ~/.claude/status_sync.sh <<'SH'
#!/bin/bash
cd ~/status 2>/dev/null || exit 0
git pull -q --rebase --autostash >/dev/null 2>&1
if [ -n "$(git status --porcelain)" ]; then git add -A && git commit -qm "자동: $(hostname -s) $(date '+%F %H:%M')" >/dev/null 2>&1; fi
timeout 30 git push -q >/dev/null 2>&1 || true
exit 0
SH
chmod +x ~/.claude/status_sync.sh
python3 - <<'PY'
import json,os
p=os.path.expanduser("~/.claude/settings.json")
try: d=json.load(open(p))
except Exception: d={}
h=d.setdefault("hooks",{}).setdefault("Stop",[])
cmd="bash ~/.claude/status_sync.sh"
if not any(cmd in json.dumps(x) for x in h):
    h.append({"matcher":"","hooks":[{"type":"command","command":cmd}]})
json.dump(d,open(p,"w"),indent=2,ensure_ascii=False)
PY
echo "STATUS_INSTALLED $DEV"; grep -c "status-rule:start" ~/.claude/CLAUDE.md
