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
c, j = call('GET', f'/v1/apps/{APP}/appStoreVersions?filter[appStoreState]=PREPARE_FOR_SUBMISSION,REJECTED'); V = j['data'][0]['id']
print('[빌드 붙이기]')
c, j = call('GET', f'/v1/builds?filter[app]={APP}&filter[preReleaseVersion.version]=1.0.0&sort=-uploadedDate&limit=5')
for b in j.get('data', []): print('  후보', b['attributes']['version'], b['attributes']['processingState'], b['attributes']['uploadedDate'][:16])
ok = [b for b in j.get('data', []) if b['attributes']['processingState'] == 'VALID' and not b['attributes']['expired']]
if not ok: print('  ✗ 처리가 끝난 1.0.0 빌드가 아직 없습니다(올린 뒤 10~30분 걸림). 나중에 다시 실행하세요.')
else:
    B = ok[0]; c, r = call('PATCH', f'/v1/appStoreVersions/{V}/relationships/build', {'data': {'type': 'builds', 'id': B['id']}})
    print('  ', '✓ 빌드', B['attributes']['version'], '붙임' if c < 300 else f'✗ {c} {json.dumps(r.get("errors", r), ensure_ascii=False)[:400]}')
print('[심사 영상]')
c, rd = call('GET', f'/v1/appStoreVersions/{V}/appStoreReviewDetail')
RD = (rd.get('data') or {}).get('id')
if not RD: print('  ✗ 심사 정보 기록이 없습니다')
else:
    c, at = call('GET', f'/v1/appStoreReviewDetails/{RD}/appStoreReviewAttachments')
    for a in at.get('data', []):
        if a['attributes'].get('fileName') == 'review_demo.mp4': call('DELETE', f'/v1/appStoreReviewAttachments/{a["id"]}'); print('  · 이전 영상 지움')
    blob = open('docs/review/review_demo.mp4', 'rb').read()
    c, js = call('POST', '/v1/appStoreReviewAttachments', {'data': {'type': 'appStoreReviewAttachments', 'attributes': {'fileName': 'review_demo.mp4', 'fileSize': len(blob)}, 'relationships': {'appStoreReviewDetail': rel('appStoreReviewDetails', RD)}}})
    if c >= 300: print('  ✗ 예약', c, json.dumps(js.get('errors', js), ensure_ascii=False)[:400])
    else:
        AID = js['data']['id']
        for op in js['data']['attributes'].get('uploadOperations', []):
            hdr = {h['name']: h['value'] for h in op.get('requestHeaders', [])}
            cc, rr = call(op['method'], op['url'], raw=blob[op['offset']:op['offset'] + op['length']], headers=hdr, noauth=True)
            if cc >= 300: print('  ✗ 올리기', cc)
        c, r = call('PATCH', f'/v1/appStoreReviewAttachments/{AID}', {'data': {'type': 'appStoreReviewAttachments', 'id': AID, 'attributes': {'uploaded': True, 'sourceFileChecksum': hashlib.md5(blob).hexdigest()}}})
        print('  ', '✓ 영상 첨부' if c < 300 else f'✗ 확정 {c} {json.dumps(r.get("errors", r), ensure_ascii=False)[:300]}')
print('[거절된 제출 항목 해결 표시]')
c, rs = call('GET', f'/v1/apps/{APP}/reviewSubmissions?limit=10')
for s in rs.get('data', []):
    if s['attributes'].get('state') != 'UNRESOLVED_ISSUES': continue
    c, its = call('GET', f'/v1/reviewSubmissions/{s["id"]}/items?limit=20')
    for it in its.get('data', []):
        cc, rr = call('PATCH', f'/v1/reviewSubmissionItems/{it["id"]}', {'data': {'type': 'reviewSubmissionItems', 'id': it['id'], 'attributes': {'resolved': True}}})
        print('  ', '✓ 해결 표시' if cc < 300 else f'✗ {cc} {json.dumps(rr.get("errors", rr), ensure_ascii=False)[:300]}')
