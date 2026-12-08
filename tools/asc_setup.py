#!/usr/bin/env python3
"""App Store Connect 준비: 번들 ID(com.mrbyun.monstuff)를 등록하고, 앱 기록이 있는지 확인한다.
애플은 '새 앱 만들기'를 API로 허용하지 않으므로, 앱 기록이 없으면 만들 때 넣을 값을 안내만 한다.
환경변수: ASC_KEY_ID, ASC_ISSUER_ID, ASC_KEY_PATH. 키 값은 출력하지 않는다."""
import json, os, time, urllib.request, urllib.error, urllib.parse
import jwt

BUNDLE = "com.mrbyun.monstuff"
BASE = "https://api.appstoreconnect.apple.com"
now = int(time.time())
TOKEN = jwt.encode({"iss": os.environ["ASC_ISSUER_ID"], "iat": now, "exp": now + 900, "aud": "appstoreconnect-v1"},
                   open(os.environ["ASC_KEY_PATH"]).read(), algorithm="ES256",
                   headers={"kid": os.environ["ASC_KEY_ID"], "typ": "JWT"})


def call(method, path, body=None):
    req = urllib.request.Request(BASE + path, method=method, data=json.dumps(body).encode() if body else None)
    req.add_header("Authorization", "Bearer " + TOKEN)
    if body:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            t = r.read().decode()
            return json.loads(t) if t.strip() else {}
    except urllib.error.HTTPError as e:
        print(f"::error::{method} {path} -> {e.code} {' '.join(e.read().decode().split())[:500]}")
        raise SystemExit(1)


q = urllib.parse.quote(BUNDLE)
ids = call("GET", f"/v1/bundleIds?filter[identifier]={q}&filter[platform]=IOS").get("data", [])
ids = [b for b in ids if b["attributes"]["identifier"] == BUNDLE]
if ids:
    print(f"번들 ID {BUNDLE} 이미 등록됨")
else:
    call("POST", "/v1/bundleIds", {"data": {"type": "bundleIds", "attributes": {"identifier": BUNDLE, "name": "Monstuff", "platform": "IOS"}}})
    print(f"번들 ID {BUNDLE} 새로 등록함 (In-App Purchase 는 기본으로 켜져 있음)")

apps = call("GET", f"/v1/apps?filter[bundleId]={q}").get("data", [])
if apps:
    a = apps[0]
    print(f"앱 기록 있음: {a['attributes']['name']} (앱 번호 {a['id']})")
    with open(os.environ.get("GITHUB_STEP_SUMMARY", "/dev/null"), "a") as f:
        f.write(f"### 준비 끝\n- 번들 ID: `{BUNDLE}`\n- 앱 기록: **{a['attributes']['name']}** (앱 번호 {a['id']})\n- 이제 ios-testflight 를 실행하면 됩니다.\n")
else:
    msg = ("앱 기록이 아직 없습니다. 애플은 API 로 새 앱 만들기를 허용하지 않아 손으로 한 번 만들어야 합니다: "
           "https://appstoreconnect.apple.com/apps → + → 새로운 앱 → 플랫폼 iOS, 이름 Monstuff, 기본 언어 한국어, "
           f"번들 ID {BUNDLE}, SKU monstuff, 사용자 액세스 전체")
    print("::warning::" + msg)
    with open(os.environ.get("GITHUB_STEP_SUMMARY", "/dev/null"), "a") as f:
        f.write(f"### 번들 ID 등록 끝, 앱 기록만 남음\n{msg}\n")
