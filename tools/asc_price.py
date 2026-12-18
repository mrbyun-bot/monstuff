#!/usr/bin/env python3
"""앱 가격을 무료로 설정한다(여러 번 실행해도 안전). 환경변수: ASC_KEY_ID, ASC_ISSUER_ID, ASC_KEY_PATH"""
import os, json, time, urllib.request, urllib.error
import jwt
API = 'https://api.appstoreconnect.apple.com'; BUNDLE = 'com.mrbyun.monstuff'
now = int(time.time())
TOK = jwt.encode({'iss': os.environ['ASC_ISSUER_ID'], 'iat': now, 'exp': now + 1150, 'aud': 'appstoreconnect-v1'},
                 open(os.environ['ASC_KEY_PATH']).read(), algorithm='ES256', headers={'kid': os.environ['ASC_KEY_ID'], 'typ': 'JWT'})
def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body else None,
                                 headers={'Authorization': 'Bearer ' + TOK, **({'Content-Type': 'application/json'} if body else {})})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read(); return r.status, (json.loads(t) if t else {})
    except urllib.error.HTTPError as e:
        t = e.read().decode()
        try: return e.code, json.loads(t)
        except Exception: return e.code, {'raw': t[:300]}
c, j = call('GET', f'/v1/apps?filter[bundleId]={BUNDLE}'); APP = j['data'][0]['id']
c, j = call('GET', f'/v1/apps/{APP}/appPriceSchedule?include=baseTerritory,manualPrices')
print('[현재 가격 설정]', c, '기본 판매 지역', (j.get('data') or {}).get('relationships', {}).get('baseTerritory', {}).get('data'), '수동 가격 수', len([x for x in j.get('included', []) if x['type'] == 'appPrices']))
pp = None; url = f'/v1/apps/{APP}/appPricePoints?filter[territory]=USA&limit=200'
while url and not pp:
    c, j = call('GET', url)
    for p in j.get('data', []):
        if p['attributes'].get('customerPrice') in ('0', '0.0', '0.00'): pp = p['id']; break
    nxt = j.get('links', {}).get('next'); url = nxt.replace(API, '') if nxt else None
print('[무료 가격 포인트]', '찾음' if pp else '못 찾음')
if pp:
    body = {'data': {'type': 'appPriceSchedules', 'relationships': {'app': {'data': {'type': 'apps', 'id': APP}},
            'baseTerritory': {'data': {'type': 'territories', 'id': 'USA'}},
            'manualPrices': {'data': [{'type': 'appPrices', 'id': '${p1}'}]}}},
            'included': [{'type': 'appPrices', 'id': '${p1}', 'attributes': {'startDate': None},
                          'relationships': {'appPricePoint': {'data': {'type': 'appPricePoints', 'id': pp}}}}]}
    c, r = call('POST', '/v1/appPriceSchedules', body)
    print('[가격 설정]', '✓ 무료로 설정' if c < 300 else f'✗ {c} {json.dumps(r.get("errors", r), ensure_ascii=False)[:500]}')
    c, j = call('GET', f'/v1/apps/{APP}/appPriceSchedule?include=manualPrices')
    print('[확인] 수동 가격 수', len([x for x in j.get('included', []) if x['type'] == 'appPrices']))
