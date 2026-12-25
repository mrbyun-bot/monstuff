#!/usr/bin/env python3
"""심사 대기 중인 1.0.3 제출을 취소하고, 같은 버전 칸을 1.0.4(빌드 156)으로 바꿔 다시 제출한다. 여러 번 실행해도 안전.
심사가 이미 시작됐거나(IN_REVIEW) 통과했으면 아무것도 바꾸지 않고 멈춘다. 환경변수: ASC_KEY_ID, ASC_ISSUER_ID, ASC_KEY_PATH"""
import os, json, time, urllib.request, urllib.error
import jwt
API = 'https://api.appstoreconnect.apple.com'; BUNDLE = 'com.mrbyun.monstuff'
OLD = '1.0.3'; NEW = '1.0.4'; BUILD = '156'
WHATS = ('진화시키기를 눌러도 진화가 끝나지 않던 문제를 고쳤어요. 전에 멈췄던 몬스터도 다시 누르면 진화해요. 광고를 보면 진화시킬 수 있어요. '
         '도감에 등급과 진화표가 생겼어요. 몬스터를 깨우다가 앱이 꺼져도 다시 켜면 이어서 깨울 수 있어요. '
         '진화하지 않는 몬스터가 처음부터 더 강해졌어요. 몬스터 카드를 친구에게 보내면 하루 한 번 코인을 받아요. 카드의 QR 코드로 친구가 바로 찍몬을 만날 수 있어요.')
now = int(time.time())
TOK = jwt.encode({'iss': os.environ['ASC_ISSUER_ID'], 'iat': now, 'exp': now + 1150, 'aud': 'appstoreconnect-v1'},
                 open(os.environ['ASC_KEY_PATH']).read(), algorithm='ES256', headers={'kid': os.environ['ASC_KEY_ID'], 'typ': 'JWT'})
def call(m, path, body=None):
    req = urllib.request.Request(API + path, method=m, data=json.dumps(body).encode() if body is not None else None,
                                 headers={'Authorization': 'Bearer ' + TOK, 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read(); return r.status, (json.loads(t) if t else {})
    except urllib.error.HTTPError as e:
        t = e.read().decode()
        try: return e.code, json.loads(t)
        except Exception: return e.code, {'raw': t[:300]}
def must(what, res, okc=(200, 201, 204)):
    c, j = res
    if c not in okc: raise SystemExit(f'✗ {what}: {c} {json.dumps(j.get("errors", j), ensure_ascii=False)[:900]}')
    print('  ✓', what); return j
def rel(t, i): return {'data': {'type': t, 'id': i}}
APP = must('앱 찾기', call('GET', f'/v1/apps?filter[bundleId]={BUNDLE}'))['data'][0]['id']
def version():
    vs = must('버전 읽기', call('GET', f'/v1/apps/{APP}/appStoreVersions?limit=10'))['data']
    for v in vs:
        if v['attributes']['versionString'] in (OLD, NEW): return v
    raise SystemExit('✗ 바꿀 버전을 찾지 못함')
bs = must('빌드 찾기', call('GET', f'/v1/builds?filter[app]={APP}&filter[version]={BUILD}&filter[preReleaseVersion.version]={NEW}'))['data']
bs = [b for b in bs if b['attributes']['processingState'] == 'VALID' and not b['attributes']['expired']]
if len(bs) != 1: raise SystemExit('✗ 쓸 수 있는 빌드가 없음')
v = version(); V = v['id']; st = v['attributes']['appStoreState']; print('시작 상태', v['attributes']['versionString'], st)
if st == 'WAITING_FOR_REVIEW' and v['attributes']['versionString'] == NEW: raise SystemExit(0)
if st == 'WAITING_FOR_REVIEW':
    subs = must('제출 찾기', call('GET', f'/v1/apps/{APP}/reviewSubmissions?limit=20'))['data']
    w = [s for s in subs if s['attributes']['state'] == 'WAITING_FOR_REVIEW']
    if len(w) != 1: raise SystemExit('✗ 취소할 제출이 하나가 아님')
    must('1.0.3 제출 취소', call('PATCH', f'/v1/reviewSubmissions/{w[0]["id"]}', {'data': {'type': 'reviewSubmissions', 'id': w[0]['id'], 'attributes': {'canceled': True}}}))
    for _ in range(30):
        time.sleep(10); v = version(); st = v['attributes']['appStoreState']
        if st in ('DEVELOPER_REJECTED', 'PREPARE_FOR_SUBMISSION'): break
if st not in ('DEVELOPER_REJECTED', 'PREPARE_FOR_SUBMISSION', 'REJECTED'): raise SystemExit(f'✗ 지금은 고칠 수 없는 상태: {st}')
must('버전 번호 1.0.4', call('PATCH', f'/v1/appStoreVersions/{V}', {'data': {'type': 'appStoreVersions', 'id': V, 'attributes': {'versionString': NEW, 'releaseType': 'AFTER_APPROVAL'}}}))
must('빌드 156 붙이기', call('PATCH', f'/v1/appStoreVersions/{V}/relationships/build', {'data': {'type': 'builds', 'id': bs[0]['id']}}))
ko = [l for l in must('문구 읽기', call('GET', f'/v1/appStoreVersions/{V}/appStoreVersionLocalizations'))['data'] if l['attributes']['locale'] == 'ko'][0]
must('업데이트 내용', call('PATCH', f'/v1/appStoreVersionLocalizations/{ko["id"]}', {'data': {'type': 'appStoreVersionLocalizations', 'id': ko['id'], 'attributes': {'whatsNew': WHATS}}}))
subs = must('제출 초안 찾기', call('GET', f'/v1/apps/{APP}/reviewSubmissions?limit=20'))['data']
d = [s for s in subs if s['attributes']['state'] == 'READY_FOR_REVIEW']
S = d[0]['id'] if d else must('제출 초안 만들기', call('POST', '/v1/reviewSubmissions', {'data': {'type': 'reviewSubmissions', 'attributes': {'platform': 'IOS'}, 'relationships': {'app': rel('apps', APP)}}}))['data']['id']
if not must('초안 항목 읽기', call('GET', f'/v1/reviewSubmissions/{S}/items'))['data']:
    must('1.0.4 심사에 추가', call('POST', '/v1/reviewSubmissionItems', {'data': {'type': 'reviewSubmissionItems', 'relationships': {'reviewSubmission': rel('reviewSubmissions', S), 'appStoreVersion': rel('appStoreVersions', V)}}}))
must('심사 제출', call('PATCH', f'/v1/reviewSubmissions/{S}', {'data': {'type': 'reviewSubmissions', 'id': S, 'attributes': {'submitted': True}}}))
time.sleep(15); a = version()['attributes']
b = call('GET', f'/v1/appStoreVersions/{V}/build')[1]['data']['attributes']['version']
print('[결과]', a['versionString'], a['appStoreState'], a['releaseType'], '빌드', b)
