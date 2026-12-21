#!/usr/bin/env python3
"""App Store Connect 입력 채우기(한국어, 여러 번 실행해도 안전). 비밀·연락처는 다루지 않는다.
하는 일: 버전 번호 1.0.0, 저작권, 콘텐츠 권한 신고, 앱 이름·부제, 설명·키워드·홍보문구·지원 URL, 카테고리,
연령 등급 설문, 심사 정보(로그인 불필요로), 판매 국가(중국 본토 제외), 스크린샷 올리기.
환경변수: ASC_KEY_ID, ASC_ISSUER_ID, ASC_KEY_PATH"""
import os, re, json, time, hashlib, urllib.request, urllib.error
import jwt
API = 'https://api.appstoreconnect.apple.com'; BUNDLE = 'com.mrbyun.monstuff'
now = int(time.time())
TOK = jwt.encode({'iss': os.environ['ASC_ISSUER_ID'], 'iat': now, 'exp': now + 1150, 'aud': 'appstoreconnect-v1'},
                 open(os.environ['ASC_KEY_PATH']).read(), algorithm='ES256', headers={'kid': os.environ['ASC_KEY_ID'], 'typ': 'JWT'})
FAIL = []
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
def step(name, res):
    code, js = res
    if code >= 300:
        print(f'  ✗ {name} ({code}) {json.dumps(js.get("errors", js), ensure_ascii=False)[:500]}'); FAIL.append(name); return None
    print(f'  ✓ {name}'); return js
def get_all(path):
    out, nxt = [], path
    while nxt:
        code, js = call('GET', path if nxt == path else nxt)
        if code >= 300: print('  ✗ GET', path, code, str(js)[:300]); return out
        out += js.get('data', []); nxt = js.get('links', {}).get('next')
    return out
def rel(t, i): return {'data': {'type': t, 'id': i}}

# ---- 문구 읽기(docs/STORE-LISTING.md 한국어 구간)
md = open('docs/STORE-LISTING.md', encoding='utf-8').read()
ko = md.split('## 한국어')[1].split('\n---\n')[0]
def field(label):
    m = re.search(r'\*\*' + label + r'[^\n]*\*\*\s*(.*?)(?=\n\*\*|\Z)', ko, re.S); return m.group(1).strip()
NAME = re.search(r'\*\*앱 이름[^\n]*:\*\*\s*(.+)', ko).group(1).strip()
SUB = re.search(r'\*\*부제[^\n]*:\*\*\s*(.+)', ko).group(1).strip()
PROMO = field('홍보 문구'); KEYW = field('키워드'); DESC = field('설명:')
print('이름', len(NAME), '부제', len(SUB), '홍보', len(PROMO), '키워드', len(KEYW), '설명', len(DESC))
SUPPORT = 'https://monstuff.mrbyun.dev/terms.html'
MARKETING = 'https://mrbyun-bot.github.io'

app = get_all(f'/v1/apps?filter[bundleId]={BUNDLE}')[0]; APP = app['id']
print('[앱]'); step('콘텐츠 권한 신고', call('PATCH', f'/v1/apps/{APP}', {'data': {'type': 'apps', 'id': APP, 'attributes': {'contentRightsDeclaration': 'DOES_NOT_USE_THIRD_PARTY_CONTENT'}}}))
vers = get_all(f'/v1/apps/{APP}/appStoreVersions?filter[appStoreState]=PREPARE_FOR_SUBMISSION'); V = vers[0]['id']
print('[버전]')
step('버전 1.0.0·저작권', call('PATCH', f'/v1/appStoreVersions/{V}', {'data': {'type': 'appStoreVersions', 'id': V, 'attributes': {'versionString': '1.0.0', 'copyright': '© 2026 Mr.Byun'}}}))
vl = [l for l in get_all(f'/v1/appStoreVersions/{V}/appStoreVersionLocalizations') if l['attributes']['locale'] == 'ko'][0]; VL = vl['id']
step('설명·키워드·홍보문구·지원URL', call('PATCH', f'/v1/appStoreVersionLocalizations/{VL}', {'data': {'type': 'appStoreVersionLocalizations', 'id': VL, 'attributes': {
    'description': DESC, 'keywords': KEYW, 'promotionalText': PROMO, 'supportUrl': SUPPORT, 'marketingUrl': MARKETING}}}))
print('[앱 정보]')
info = get_all(f'/v1/apps/{APP}/appInfos')[0]; AI = info['id']
il = [l for l in get_all(f'/v1/appInfos/{AI}/appInfoLocalizations') if l['attributes']['locale'] == 'ko'][0]
step('앱 이름·부제', call('PATCH', f'/v1/appInfoLocalizations/{il["id"]}', {'data': {'type': 'appInfoLocalizations', 'id': il['id'], 'attributes': {'name': NAME, 'subtitle': SUB}}}))
step('카테고리 게임/캐주얼', call('PATCH', f'/v1/appInfos/{AI}', {'data': {'type': 'appInfos', 'id': AI, 'relationships': {
    'primaryCategory': rel('appCategories', 'GAMES'), 'primarySubcategoryOne': rel('appCategories', 'GAMES_CASUAL'), 'primarySubcategoryTwo': rel('appCategories', 'GAMES_ROLE_PLAYING')}}}))
print('[연령 등급 설문]')
c, ar = call('GET', f'/v1/appInfos/{AI}/ageRatingDeclaration'); AR = ar['data']['id']
want = {'alcoholTobaccoOrDrugUseOrReferences': 'NONE', 'contests': 'NONE', 'gamblingSimulated': 'NONE', 'gunsOrOtherWeapons': 'NONE', 'horrorOrFearThemes': 'NONE',
        'matureOrSuggestiveThemes': 'NONE', 'medicalOrTreatmentInformation': 'NONE', 'profanityOrCrudeHumor': 'NONE', 'sexualContentGraphicAndNudity': 'NONE',
        'sexualContentOrNudity': 'NONE', 'violenceCartoonOrFantasy': 'INFREQUENT_OR_MILD', 'violenceRealistic': 'NONE', 'violenceRealisticProlongedGraphicOrSadistic': 'NONE',
        'gambling': False, 'lootBox': False, 'socialMedia': False, 'sharedLocation': False, 'datingAndRelationships': False, 'messagingAndChat': False, 'parentalControls': False, 'ageAssurance': False, 'unrestrictedWebAccess': False,
        'userGeneratedContent': False, 'healthOrWellnessTopics': False, 'advertising': True}
print('  설문 항목:', sorted(ar['data']['attributes']))
want = {k: v for k, v in want.items() if k in ar['data']['attributes']}
print('  보낼 항목:', sorted(want))
code, js = call('PATCH', f'/v1/ageRatingDeclarations/{AR}', {'data': {'type': 'ageRatingDeclarations', 'id': AR, 'attributes': want}})
if code >= 300:
    print('  전체 한 번에 실패', code, json.dumps(js.get('errors', js), ensure_ascii=False)[:700]); FAIL.append('연령 등급')
else: print('  ✓ 연령 등급 설문 저장:', {k: v for k, v in js['data']['attributes'].items() if v not in (None,)})
print('[심사 정보]')
c, rd = call('GET', f'/v1/appStoreVersions/{V}/appStoreReviewDetail')
if c == 200 and rd.get('data'):
    RD = rd['data']['id']; notes = rd['data']['attributes'].get('notes') or ''
    print('  메모에 자리표시자 남음:', '<REVIEW_CODE>' in notes, '| 메모 길이', len(notes))
    step('로그인 불필요로 표시', call('PATCH', f'/v1/appStoreReviewDetails/{RD}', {'data': {'type': 'appStoreReviewDetails', 'id': RD, 'attributes': {'demoAccountRequired': False}}}))
print('[판매 국가]')
terr = get_all('/v1/territories?limit=200'); ids = [t['id'] for t in terr]; print('  국가 수', len(ids), '| 중국 포함 목록:', 'CHN' in ids)
inc = [{'type': 'territoryAvailabilities', 'id': '${t%s}' % i, 'attributes': {'available': t != 'CHN'}, 'relationships': {'territory': rel('territories', t)}} for i, t in enumerate(ids)]
body = {'data': {'type': 'appAvailabilities', 'attributes': {'availableInNewTerritories': True}, 'relationships': {'app': rel('apps', APP),
        'territoryAvailabilities': {'data': [{'type': 'territoryAvailabilities', 'id': x['id']} for x in inc]}}}, 'included': inc}
c0, a0 = call('GET', f'/v1/apps/{APP}/appAvailabilityV2')
if c0 == 200 and a0.get('data'):
    print('  · 판매 국가는 이미 설정돼 있음')
else:
    step('판매 국가 설정(중국 본토 제외)', call('POST', '/v2/appAvailabilities', body))
print('[스크린샷]')
sets = get_all(f'/v1/appStoreVersionLocalizations/{VL}/appScreenshotSets'); S = None
for s in sets:
    if s['attributes']['screenshotDisplayType'] == 'APP_IPHONE_67': S = s['id']
if not S:
    js = step('스크린샷 세트(6.7인치)', call('POST', '/v1/appScreenshotSets', {'data': {'type': 'appScreenshotSets', 'attributes': {'screenshotDisplayType': 'APP_IPHONE_67'}, 'relationships': {'appStoreVersionLocalization': rel('appStoreVersionLocalizations', VL)}}}))
    S = js['data']['id'] if js else None
if S:
    for sh in get_all(f'/v1/appScreenshotSets/{S}/appScreenshots'): call('DELETE', f'/v1/appScreenshots/{sh["id"]}')
    ids_done = []
    for i in range(1, 7):
        blob = open(f'store/ko/store_{i}.png', 'rb').read()
        js = step(f'스크린샷 {i} 예약', call('POST', '/v1/appScreenshots', {'data': {'type': 'appScreenshots', 'attributes': {'fileName': f'store_{i}.png', 'fileSize': len(blob)}, 'relationships': {'appScreenshotSet': rel('appScreenshotSets', S)}}}))
        if not js: continue
        sid = js['data']['id']
        for op in js['data']['attributes'].get('uploadOperations', []):
            hdr = {h['name']: h['value'] for h in op.get('requestHeaders', [])}
            cc, rr = call(op['method'], op['url'], raw=blob[op['offset']:op['offset'] + op['length']], headers=hdr, noauth=True)
            if cc >= 300: print('  ✗ 올리기', cc, str(rr)[:200]); FAIL.append(f'upload {i}')
        step(f'스크린샷 {i} 확정', call('PATCH', f'/v1/appScreenshots/{sid}', {'data': {'type': 'appScreenshots', 'id': sid, 'attributes': {'uploaded': True, 'sourceFileChecksum': hashlib.md5(blob).hexdigest()}}}))
        ids_done.append(sid)
    if ids_done: step('스크린샷 순서', call('PATCH', f'/v1/appScreenshotSets/{S}/relationships/appScreenshots', {'data': [{'type': 'appScreenshots', 'id': x} for x in ids_done]}))
print('\n실패 항목:', FAIL or '없음')
