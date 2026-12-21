#!/usr/bin/env python3
"""제출 직전 마무리(여러 번 실행해도 안전): 1.0.0 빌드를 버전에 붙이고, 심사용 실행 영상을 첨부한다.
환경변수: ASC_KEY_ID, ASC_ISSUER_ID, ASC_KEY_PATH"""
import os, json, time, hashlib, urllib.request, urllib.error
import jwt
API = 'https://api.appstoreconnect.apple.com'; BUNDLE = 'com.mrbyun.monstuff'
now = int(time.time())
TOK = jwt.encode({'iss': os.environ['ASC_ISSUER_ID'], 'iat': now, 'exp': now + 1150, 'aud': 'appstoreconnect-v1'},
                 open(os.environ['ASC_KEY_PATH']).read(), algorithm='ES256', headers={'kid': os.environ['ASC_KEY_ID'], 'typ': 'JWT'})
def call(method, path, body=None, raw=None, headers=None, noauth=False):
    url = path if path.startswith('http') else API + path
    h = {} if noauth else {'Authorization': 'Bearer ' + TOK}
    if body is not None: h['Content-Type'] = 'application/json'
    if headers: h.update(headers)
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(url, method=method, data=data, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            t = r.read(); return r.status, (json.loads(t) if t and t[:1] in b'{[' else {})
    except urllib.error.HTTPError as e:
        t = e.read().decode()
        try: js = json.loads(t)
        except Exception: js = {'raw': t}
        return e.code, js
def rel(t, i): return {'data': {'type': t, 'id': i}}
c, j = call('GET', f'/v1/apps?filter[bundleId]={BUNDLE}'); APP = j['data'][0]['id']
c, j = call('GET', f'/v1/apps/{APP}/appStoreVersions?limit=5')
for v in j.get('data', []): print('  버전', v['attributes']['versionString'], v['attributes']['appStoreState'])
LIVE = [v for v in j.get('data', []) if v['attributes']['appStoreState'] in ('READY_FOR_SALE', 'PREPARE_FOR_SUBMISSION', 'REJECTED')]
for v in LIVE:
    c, ls = call('GET', f'/v1/appStoreVersions/{v["id"]}/appStoreVersionLocalizations')
    for l in ls.get('data', []):
        cc, rr = call('PATCH', f'/v1/appStoreVersionLocalizations/{l["id"]}', {'data': {'type': 'appStoreVersionLocalizations', 'id': l['id'], 'attributes': {'marketingUrl': 'https://monstuff.mrbyun.dev'}}})
        print('  ', v['attributes']['appStoreState'], l['attributes']['locale'], '✓ 마케팅 주소 저장' if cc < 300 else f'✗ {cc} {json.dumps(rr.get("errors", rr), ensure_ascii=False)[:300]}')
