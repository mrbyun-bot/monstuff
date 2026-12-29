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
r = subprocess.run(["adb", "install", "-r", "universal.apk"], capture_output=True, text=True); print("설치:", r.stdout[-200:], r.stderr[-500:])
if r.returncode: sys.exit(1)
adb("shell", "cmd", "locale", "set-app-locales", PKG, "--locales", "ko-KR")
adb("logcat", "-c"); adb("shell", "monkey", "-p", PKG, "-c", "android.intent.category.LAUNCHER", "1")
time.sleep(25); shot("시작"); ok = alive(); print("켜짐:", ok)
for i in range(16):
    ns = nodes(); print("화면", i, [t for t, *_ in ns][:30])
    if not any(tap(w) for w in ("Wait", "대기", "알겠어요", "다음", "시작하기", "시작", "확인", "확인했어요", "건너뛰기", "닫기")): break
    shot(f"안내{i}")
foc = lambda: adb("shell", "dumpsys", "window").split("mCurrentFocus=")[-1][:110].strip()
tap("시작하기"); adb("shell", "input", "tap", "540", "300"); time.sleep(2)
adb("shell", "input", "keyevent", "4"); time.sleep(2)
if PKG not in foc(): adb("shell", "monkey", "-p", PKG, "-c", "android.intent.category.LAUNCHER", "1"); time.sleep(6)
opened = False
for _ in range(4):
    tap("설정"); opened = any("문의하기" in t for t, *_ in nodes())
    if opened: break
shot("설정"); adb("shell", "input", "keyevent", "4"); time.sleep(2); shot("설정뒤로")
print("설정 열림:", opened, "| 뒤로 가기 뒤 창 닫힘:", not any("문의하기" in t for t, *_ in nodes()), "| 앱에 남음:", PKG in foc())
if PKG not in foc(): adb("shell", "monkey", "-p", PKG, "-c", "android.intent.category.LAUNCHER", "1"); time.sleep(6)
tap("홈"); print("찍기", tap("새 물건 찍기")); time.sleep(3); shot("찍기")
for i in range(9 if os.environ.get("SHOOT") == "true" else 0):
    print("찍기화면", i, [t for t, *_ in nodes()][:25], adb("shell", "dumpsys", "window").split("mCurrentFocus=")[-1][:110].strip())
    if not any(tap(w, False) for w in ("카메라 열기", "동의하고", "While using", "앱 사용 중", "Only this time", "NEXT", "Next", "다음", "Shutter", "Take photo", "Capture", "Done", "OK")): break
    time.sleep(4); shot(f"찍기{i}")
time.sleep(5); shot("찍기끝")
ok = ok and alive(); log = adb("logcat", "-d")
open("smoke/log.txt", "w").write("\n".join(l for l in log.splitlines() if re.search(r"FATAL|AndroidRuntime|Capacitor|chromium|Ads ", l))[-200000:])
mask = lambda l: re.sub(r"ca-app-pub-\d+[~/]\d+", "(광고 번호)", re.sub(r"\b[A-F0-9]{32}\b", "(기기)", l))
for l in [l for l in log.splitlines() if re.search(r"\bAds\b|AdMob|AgeRange|나이 확인|배너|UserMessagingPlatform", l)][:70]: print("광고기록:", mask(l)[:260])
bad = [l for l in log.splitlines() if "FATAL EXCEPTION" in l]; print("앱 살아 있음:", ok, "| 비정상 종료:", len(bad)); print("\n".join(l for l in log.splitlines() if "AndroidRuntime" in l)[:3000])
import base64, glob, io
from PIL import Image
fs = sorted(glob.glob("smoke/*.png")); W, H, C = 270, 600, 6
sheet = Image.new("RGB", (C*(W+8), -(-len(fs)//C)*(H+8)), "#888")
for i, f in enumerate(fs): sheet.paste(Image.open(f).convert("RGB").resize((W, H)), (i % C*(W+8), i//C*(H+8)))
b = io.BytesIO(); sheet.save(b, "JPEG", quality=72); e = base64.b64encode(b.getvalue()).decode()
for i in range(0, len(e), 4000): print("IMG:" + e[i:i+4000])
sys.exit(0 if ok and not bad else 1)
