#!/usr/bin/env python3
"""1.0.2 심사 준비(여러 번 실행해도 안전): 버전 만들기, 업데이트 내용·마케팅 URL, 빌드 붙이기.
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

NEW='1.0.2'; BUILD='152'; MARKETING='https://mrbyun-bot.github.io'; SUPPORT='https://monstuff.mrbyun.dev/terms.html'
WHATS='몬스터 카드를 친구에게 보내면 하루 한 번 코인을 받아요. 카드에 QR 코드를 넣어서 친구가 바로 찍몬을 만날 수 있어요. 하단 광고 배너가 안 나오던 문제를 고쳤어요.'
print('[버전 만들기]')
c, j = call('GET', f'/v1/apps/{APP}/appStoreVersions?filter[appStoreState]=PREPARE_FOR_SUBMISSION')
if j.get('data'):
    V = j['data'][0]['id']; vs = j['data'][0]['attributes']['versionString']; print('  · 이미 있음', vs)
    if vs != NEW: raise SystemExit('✗ 준비 중인 버전이 다릅니다')
else:
    c, j = call('POST', '/v1/appStoreVersions', {'data': {'type': 'appStoreVersions', 'attributes': {'platform': 'IOS', 'versionString': NEW, 'releaseType': 'AFTER_APPROVAL', 'copyright': '© 2026 Mr.Byun'}, 'relationships': {'app': rel('apps', APP)}}})
    print('  ', '✓ 만듦' if c < 300 else f'✗ {c} {json.dumps(j.get("errors", j), ensure_ascii=False)[:400]}')
    V = j['data']['id']
print('[업데이트 내용·URL]')
c, ls = call('GET', f'/v1/appStoreVersions/{V}/appStoreVersionLocalizations')
ko = [l for l in ls.get('data', []) if l['attributes']['locale'] == 'ko']
if not ko: print('  ✗ ko 현지화 없음')
else:
    c, r = call('PATCH', f'/v1/appStoreVersionLocalizations/{ko[0]["id"]}', {'data': {'type': 'appStoreVersionLocalizations', 'id': ko[0]['id'], 'attributes': {'whatsNew': WHATS, 'marketingUrl': MARKETING, 'supportUrl': SUPPORT}}})
    print('  ', '✓ 저장' if c < 300 else f'✗ {c} {json.dumps(r.get("errors", r), ensure_ascii=False)[:400]}')
print('[빌드 붙이기]')
c, j = call('GET', f'/v1/builds?filter[app]={APP}&filter[preReleaseVersion.version]={NEW}&sort=-uploadedDate&limit=5')
for b in j.get('data', []): print('  후보', b['attributes']['version'], b['attributes']['processingState'], b['attributes']['uploadedDate'][:16])
ok = [b for b in j.get('data', []) if b['attributes']['processingState'] == 'VALID' and not b['attributes']['expired'] and b['attributes']['version'] == BUILD]
if not ok: print('  ✗ 처리가 끝난 빌드가 아직 없습니다. 나중에 다시 실행하세요.')
else:
    B = ok[0]; c, r = call('PATCH', f'/v1/appStoreVersions/{V}/relationships/build', {'data': {'type': 'builds', 'id': B['id']}})
    print('  ', '✓ 빌드', B['attributes']['version'], '붙임' if c < 300 else f'✗ {c} {json.dumps(r.get("errors", r), ensure_ascii=False)[:400]}')
print('[스크린샷 확인]')
if ko:
    c, ss = call('GET', f'/v1/appStoreVersionLocalizations/{ko[0]["id"]}/appScreenshotSets?include=appScreenshots&limit=20')
    for x in ss.get('data', []): print('  ', x['attributes']['screenshotDisplayType'], len(x['relationships']['appScreenshots'].get('data', [])), '장')
print('[심사 정보 확인]')
c, rd = call('GET', f'/v1/appStoreVersions/{V}/appStoreReviewDetail')
print('  ', '✓ 있음' if (rd.get('data') or {}).get('id') else '✗ 없음(이전 버전 것이 안 따라옴)')

c, v = call('GET', f'/v1/appStoreVersions/{V}?include=build')
a = v['data']['attributes']; print('[결과]', a['versionString'], a.get('appStoreState'), a.get('releaseType'), '빌드', [i['attributes']['version'] for i in v.get('included', []) if i['type'] == 'builds'])
