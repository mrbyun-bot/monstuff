"""가상 안드로이드 폰에서 찍몬을 설치해 켜고, 버튼을 눌러 가며 화면을 저장한다. 앱이 꺼지면 실패로 끝난다."""
import os, re, subprocess, sys, time, xml.etree.ElementTree as ET
PKG = "com.mrbyun.monstuff"; os.makedirs("smoke", exist_ok=True); n = 0
def adb(*a, b=False):
    r = subprocess.run(["adb", *a], capture_output=True, timeout=120); return r.stdout if b else r.stdout.decode("utf-8", "replace")
def shot(name):
    global n; n += 1; open(f"smoke/{n:02d}_{name}.png", "wb").write(adb("exec-out", "screencap", "-p", b=True))
def nodes():
    adb("shell", "uiautomator", "dump", "/sdcard/u.xml"); x = adb("shell", "cat", "/sdcard/u.xml"); out = []
    try: root = ET.fromstring(x[x.index("<"):])
    except Exception: return out
    for e in root.iter("node"):
        t = (e.get("text") or e.get("content-desc") or "").strip(); m = list(map(int, re.findall(r"\d+", e.get("bounds", ""))))
        if t and len(m) == 4 and m[2] > m[0] and m[3] > m[1]: out.append((t, (m[0]+m[2])//2, (m[1]+m[3])//2, e.get("clickable")))
    return out
def alive(): return bool(adb("shell", "pidof", PKG).strip())
def tap(want, exact=True):
    for t, x, y, _ in nodes():
        if (t == want) if exact else (want in t): adb("shell", "input", "tap", str(x), str(y)); print("누름:", t); time.sleep(2.5); return True
    return False
print(adb("install", "-r", "universal.apk"))
adb("shell", "cmd", "locale", "set-app-locales", PKG, "--locales", "ko-KR")
adb("logcat", "-c"); adb("shell", "monkey", "-p", PKG, "-c", "android.intent.category.LAUNCHER", "1")
time.sleep(25); shot("시작"); ok = alive(); print("켜짐:", ok)
for i in range(16):
    ns = nodes(); print("화면", i, [t for t, *_ in ns][:30])
    if not any(tap(w) for w in ("Wait", "대기", "알겠어요", "다음", "시작하기", "시작", "확인", "확인했어요", "건너뛰기", "닫기")): break
    shot(f"안내{i}")
for s in ("홈", "코인", "탐험", "도감", "홈"):
    print("메뉴", s, tap(s)); tap("알겠어요"); time.sleep(6); shot("메뉴_" + s); print([t for t, *_ in nodes()][:30])
ok = ok and alive(); log = adb("logcat", "-d")
open("smoke/log.txt", "w").write("\n".join(l for l in log.splitlines() if re.search(r"FATAL|AndroidRuntime|Capacitor|chromium|Ads ", l))[-200000:])
bad = [l for l in log.splitlines() if "FATAL EXCEPTION" in l]; print("앱 살아 있음:", ok, "| 비정상 종료:", len(bad)); print("\n".join(l for l in log.splitlines() if "AndroidRuntime" in l)[:3000])
sys.exit(0 if ok and not bad else 1)
