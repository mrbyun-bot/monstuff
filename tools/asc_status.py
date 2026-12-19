#!/usr/bin/env python3
"""App Store Connect 현재 상태를 읽기만 한다(아무것도 바꾸지 않음). 연락처·메모 내용은 출력하지 않고 있는지 없는지만 적는다.
환경변수: ASC_KEY_ID, ASC_ISSUER_ID, ASC_KEY_PATH"""
import json, os, time, urllib.request, urllib.error
import jwt
BUNDLE = "com.mrbyun.monstuff"; BASE = "https://api.appstoreconnect.apple.com"
now = int(time.time())
TOKEN = jwt.encode({"iss": os.environ["ASC_ISSUER_ID"], "iat": now, "exp": now + 900, "aud": "appstoreconnect-v1"},
                   open(os.environ["ASC_KEY_PATH"]).read(), algorithm="ES256", headers={"kid": os.environ["ASC_KEY_ID"], "typ": "JWT"})
def get(path):
    req = urllib.request.Request(BASE + path); req.add_header("Authorization", "Bearer " + TOKEN)
    try:
        with urllib.request.urlopen(req, timeout=60) as r: return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        return e.code, {"err": " ".join(e.read().decode().split())[:200]}
def show(title, path, fn):
    c, j = get(path)
    print(f"[{title}] HTTP {c}")
    if c == 200:
        try: fn(j)
        except Exception as e: print("  (해석 실패)", e)
    else: print("  ", j.get("err"))
c, j = get(f"/v1/apps?filter[bundleId]={BUNDLE}")
if not j.get("data"): print("앱 기록 없음"); raise SystemExit(0)
A = j["data"][0]; APP = A["id"]; a = A["attributes"]
print("앱:", a.get("name"), "| 기본 언어:", a.get("primaryLocale"), "| 콘텐츠 권한 신고:", a.get("contentRightsDeclaration"))
show("버전", f"/v1/apps/{APP}/appStoreVersions?limit=10", lambda j: [print("  ", v["attributes"]["versionString"], v["attributes"]["platform"], v["attributes"]["appStoreState"], v["attributes"].get("releaseType")) for v in j["data"]])
c, vs = get(f"/v1/apps/{APP}/appStoreVersions?limit=10"); VERS = vs.get("data", []) if c == 200 else []
for v in VERS:
    VID = v["id"]; print(f"--- 버전 {v['attributes']['versionString']} ({v['attributes']['appStoreState']})")
    def locs(j):
        for l in j["data"]:
            t = l["attributes"]
            print("  현지화", t["locale"], "| 설명", len(t.get("description") or ""), "| 키워드", len(t.get("keywords") or ""), "| 홍보문구", len(t.get("promotionalText") or ""), "| 지원URL", bool(t.get("supportUrl")), "| 마케팅URL", bool(t.get("marketingUrl")))
    show("버전 현지화", f"/v1/appStoreVersions/{VID}/appStoreVersionLocalizations", locs)
    c, lj = get(f"/v1/appStoreVersions/{VID}/appStoreVersionLocalizations")
    for l in (lj.get("data", []) if c == 200 else []):
        def sets(j, loc=l["attributes"]["locale"]):
            if not j["data"]: print("  스크린샷 세트 없음", loc)
            for s in j["data"]:
                c2, im = get(f"/v1/appScreenshotSets/{s['id']}/appScreenshots")
                n = len(im.get("data", [])) if c2 == 200 else "?"
                st = [x["attributes"]["assetDeliveryState"]["state"] for x in im.get("data", [])] if c2 == 200 else []
                print("  스크린샷", loc, s["attributes"]["screenshotDisplayType"], n, "장", sorted(set(st)))
        show("스크린샷", f"/v1/appStoreVersionLocalizations/{l['id']}/appScreenshotSets", sets)
    show("연결된 빌드", f"/v1/appStoreVersions/{VID}/build", lambda j: print("  ", (j["data"] or {}).get("attributes", {}).get("version") if j.get("data") else "붙은 빌드 없음"))
    def rd(j):
        d = j.get("data")
        if not d: print("  심사 정보 없음"); return
        t = d["attributes"]; print("  연락처 이름", bool(t.get("contactFirstName")), "전화", bool(t.get("contactPhone")), "이메일", bool(t.get("contactEmail")), "| 로그인 필요", t.get("demoAccountRequired"), "| 메모 길이", len(t.get("notes") or ""))
    show("심사 정보", f"/v1/appStoreVersions/{VID}/appStoreReviewDetail", rd)
show("앱 정보", f"/v1/apps/{APP}/appInfos", lambda j: [print("  ", i["attributes"].get("appStoreState"), "| 연령등급(옛)", i["attributes"].get("appStoreAgeRating"), "| 새 연령등급", i["attributes"].get("ageRatingOverride") or i["attributes"].get("kidsAgeBand")) for i in j["data"]])
c, ij = get(f"/v1/apps/{APP}/appInfos")
for i in (ij.get("data", []) if c == 200 else []):
    show("앱 정보 현지화", f"/v1/appInfos/{i['id']}/appInfoLocalizations", lambda j: [print("  ", l["attributes"]["locale"], "이름", l["attributes"].get("name"), "| 부제", len(l["attributes"].get("subtitle") or ""), "| 처리방침URL", bool(l["attributes"].get("privacyPolicyUrl"))) for l in j["data"]])
    show("카테고리", f"/v1/appInfos/{i['id']}/primaryCategory", lambda j: print("  ", (j.get("data") or {}).get("id")))
    show("연령 등급 설문", f"/v1/appInfos/{i['id']}/ageRatingDeclaration", lambda j: print("  ", {k: v for k, v in j["data"]["attributes"].items() if v is not None}))
def terr(j):
    ids = [t["id"] for t in j["data"]]; print("  항목 수", len(ids))
c, tj = get(f"/v2/appAvailabilities/{APP}/territoryAvailabilities?limit=200&include=territory")
if c == 200:
    d = tj.get("data", []); chn = [t for t in d if t.get("relationships", {}).get("territory", {}).get("data", {}).get("id") == "CHN"]
    print("[판매 국가] 항목", len(d), "| 중국 본토:", chn[0]["attributes"].get("available") if chn else "항목 없음")
else: print("[판매 국가] HTTP", c, tj.get("err"))
show("TestFlight 빌드", f"/v1/builds?filter[app]={APP}&sort=-uploadedDate&limit=6", lambda j: [print("  ", b["attributes"]["version"], b["attributes"]["processingState"], "만료", b["attributes"]["expired"], b["attributes"]["uploadedDate"][:16]) for b in j["data"]])
show("인앱 결제", f"/v1/apps/{APP}/inAppPurchasesV2?limit=20", lambda j: print("  상품", len(j["data"]), [x["attributes"]["productId"] for x in j["data"]]))
show("가격", f"/v1/apps/{APP}/appPriceSchedule", lambda j: print("  가격 일정 있음:", bool(j.get("data"))))
show("심사 제출 목록", f"/v1/apps/{APP}/reviewSubmissions?limit=10", lambda j: [print("  ", s["id"][:8], s["attributes"].get("state"), (s["attributes"].get("submittedDate") or "")[:16]) for s in j["data"]])
