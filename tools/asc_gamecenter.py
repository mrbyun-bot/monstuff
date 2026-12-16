#!/usr/bin/env python3
"""Game Center 설정 (여러 번 실행해도 안전): 번들 ID 기능 켜기, 순위표 2개, 업적 8개, 한·영 문구, 업적 그림.
환경 변수: ASC_KEY_ID, ASC_ISSUER_ID, ASC_KEY_PATH"""
import os, json, time, hashlib, urllib.request, urllib.error
import jwt

API = 'https://api.appstoreconnect.apple.com'
BUNDLE = 'com.mrbyun.monstuff'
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
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read(); return r.status, (json.loads(t) if t and t[:1] in b'{[' else {})
    except urllib.error.HTTPError as e:
        t = e.read().decode()
        try: js = json.loads(t)
        except Exception: js = {'raw': t}
        return e.code, js


def step(name, res, quiet_dup=False):
    code, js = res
    if code >= 300:
        msg = json.dumps(js.get('errors', js), ensure_ascii=False)[:600]
        if quiet_dup and code == 409: print(f'  · {name} (이미 있음)'); return None
        print(f'  ✗ {name} ({code}) {msg}'); FAIL.append(name); return None
    print(f'  ✓ {name}'); return js


def get_all(path):
    out, nxt = [], path
    while nxt:
        code, js = call('GET', nxt)
        if code >= 300: print('  ✗ GET', path, code, str(js)[:300]); return out
        out += js.get('data', []); nxt = js.get('links', {}).get('next')
    return out


def rel(t, i): return {'data': {'type': t, 'id': i}}


app = get_all(f'/v1/apps?filter[bundleId]={BUNDLE}')[0]; APP = app['id']; print('앱', APP)

print('[번들 ID 기능]')
bid = get_all(f'/v1/bundleIds?filter[identifier]={BUNDLE}')[0]['id']
caps = get_all(f'/v1/bundleIds/{bid}/bundleIdCapabilities')
if any(c['attributes'].get('capabilityType') == 'GAME_CENTER' for c in caps): print('  · Game Center 기능 이미 켜짐')
else: step('Game Center 기능 켜기', call('POST', '/v1/bundleIdCapabilities', {'data': {'type': 'bundleIdCapabilities', 'attributes': {'capabilityType': 'GAME_CENTER'}, 'relationships': {'bundleId': rel('bundleIds', bid)}}}))

print('[Game Center 정보]')
code, js = call('GET', f'/v1/apps/{APP}/gameCenterDetail')
if code < 300 and js.get('data'): GCD = js['data']['id']; print('  · 이미 있음', GCD)
else:
    js = step('Game Center 만들기', call('POST', '/v1/gameCenterDetails', {'data': {'type': 'gameCenterDetails', 'attributes': {}, 'relationships': {'app': rel('apps', APP)}}}))
    GCD = js['data']['id'] if js else None
if not GCD: raise SystemExit('Game Center 정보를 만들 수 없습니다: ' + str(FAIL))

LOCS = ['ko', 'en-US']
print('[순위표]')
BOARDS = [  # vendor id, 참조 이름, ko(이름, 단위), en(이름, 단위)
    ('monstuff.dex', 'Monster Count', ('모은 몬스터', '마리'), ('Monsters Collected', 'monsters')),
    ('monstuff.income', 'Best Income', ('최고 초당 수입', '코인'), ('Best Income per Second', 'coins')),
]
have = {x['attributes']['vendorIdentifier']: x for x in get_all(f'/v1/gameCenterDetails/{GCD}/gameCenterLeaderboards')}
for vid, ref, ko, en in BOARDS:
    if vid in have: LBID = have[vid]['id']; print(f'  · {vid} 이미 있음')
    else:
        js = step(f'순위표 {vid}', call('POST', '/v1/gameCenterLeaderboards', {'data': {'type': 'gameCenterLeaderboards', 'attributes': {
            'defaultFormatter': 'INTEGER', 'referenceName': ref, 'vendorIdentifier': vid, 'submissionType': 'BEST_SCORE',
            'scoreSortType': 'DESC', 'scoreRangeStart': '0', 'scoreRangeEnd': '9000000000000000'}, 'relationships': {'gameCenterDetail': rel('gameCenterDetails', GCD)}}}))
        LBID = js['data']['id'] if js else None
    if not LBID: continue
    got = {l['attributes']['locale'] for l in get_all(f'/v1/gameCenterLeaderboards/{LBID}/localizations')}
    for loc, (n, suf) in zip(LOCS, (ko, en)):
        if loc in got: continue
        step(f'순위표 문구 {vid} {loc}', call('POST', '/v1/gameCenterLeaderboardLocalizations', {'data': {'type': 'gameCenterLeaderboardLocalizations', 'attributes': {
            'locale': loc, 'name': n, 'formatterOverride': 'INTEGER', 'formatterSuffix': suf, 'formatterSuffixSingular': suf}, 'relationships': {'gameCenterLeaderboard': rel('gameCenterLeaderboards', LBID)}}}))

ACH = [  # key, 점수, ko(이름, 전, 후), en
    ('first_monster', 10, ('첫 몬스터', '물건을 찍어 첫 몬스터를 깨워 보세요.', '첫 몬스터를 깨웠어요!'), ('First Monster', 'Photograph an object to wake your first monster.', 'You woke your first monster!')),
    ('dex_10', 20, ('도감 10마리', '도감에 몬스터 10마리를 모아 보세요.', '도감에 10마리를 모았어요!'), ('10 Monsters', 'Collect 10 monsters in your dex.', 'You collected 10 monsters!')),
    ('dex_30', 40, ('도감 30마리', '도감에 몬스터 30마리를 모아 보세요.', '도감에 30마리를 모았어요!'), ('30 Monsters', 'Collect 30 monsters in your dex.', 'You collected 30 monsters!')),
    ('legend', 50, ('전설 몬스터', '아주 드문 금빛 전설 몬스터를 만나 보세요.', '전설 몬스터를 만났어요!'), ('Legendary', 'Meet a rare golden legendary monster.', 'You met a legendary monster!')),
    ('first_evolve', 20, ('첫 진화', '몬스터를 처음으로 진화시켜 보세요.', '첫 진화를 시켰어요!'), ('First Evolution', 'Evolve a monster for the first time.', 'You evolved a monster!')),
    ('slots_5', 30, ('일하는 자리 5개', '몬스터가 일하는 자리를 5개까지 늘려 보세요.', '일하는 자리가 5개가 됐어요!'), ('5 Work Slots', 'Expand your work slots to 5.', 'You have 5 work slots!')),
    ('market', 20, ('시장 열기', '코인을 모아 시장을 열어 보세요.', '시장을 열었어요!'), ('Market Opened', 'Earn enough coins to open the Market.', 'You opened the Market!')),
    ('boss', 30, ('첫 보스 격파', '탐험에서 보스를 처음 쓰러뜨려 보세요.', '보스를 쓰러뜨렸어요!'), ('First Boss', 'Defeat a boss in an expedition.', 'You defeated a boss!')),
]
print('[업적]')
have = {x['attributes']['vendorIdentifier']: x for x in get_all(f'/v1/gameCenterDetails/{GCD}/gameCenterAchievements')}
for key, pts, ko, en in ACH:
    vid = 'monstuff.' + key
    if vid in have: AID = have[vid]['id']; print(f'  · {key} 이미 있음')
    else:
        js = step(f'업적 {key}', call('POST', '/v1/gameCenterAchievements', {'data': {'type': 'gameCenterAchievements', 'attributes': {
            'referenceName': key, 'vendorIdentifier': vid, 'points': pts, 'showBeforeEarned': True, 'repeatable': False}, 'relationships': {'gameCenterDetail': rel('gameCenterDetails', GCD)}}}))
        AID = js['data']['id'] if js else None
    if not AID: continue
    locs = {l['attributes']['locale']: l for l in get_all(f'/v1/gameCenterAchievements/{AID}/localizations')}
    for loc, (n, b, a) in zip(LOCS, (ko, en)):
        if loc in locs: LID = locs[loc]['id']
        else:
            js = step(f'  문구 {key} {loc}', call('POST', '/v1/gameCenterAchievementLocalizations', {'data': {'type': 'gameCenterAchievementLocalizations', 'attributes': {
                'locale': loc, 'name': n, 'beforeEarnedDescription': b, 'afterEarnedDescription': a}, 'relationships': {'gameCenterAchievement': rel('gameCenterAchievements', AID)}}}))
            LID = js['data']['id'] if js else None
        if not LID: continue
        # 그림 (이미 올라가 있으면 건너뜀)
        code, im = call('GET', f'/v1/gameCenterAchievementLocalizations/{LID}/gameCenterAchievementImage')
        if code < 300 and im.get('data'):
            st = ((im['data'].get('attributes') or {}).get('assetDeliveryState') or {}).get('state')
            if st == 'COMPLETE': continue
            call('DELETE', f'/v1/gameCenterAchievementImages/{im["data"]["id"]}')   # 올리다 만 것은 지우고 다시
        path = f'tools/gc_icons/{key}.png'; blob = open(path, 'rb').read()
        js = step(f'  그림 예약 {key} {loc}', call('POST', '/v1/gameCenterAchievementImages', {'data': {'type': 'gameCenterAchievementImages', 'attributes': {
            'fileName': f'{key}.png', 'fileSize': len(blob)}, 'relationships': {'gameCenterAchievementLocalization': rel('gameCenterAchievementLocalizations', LID)}}}))
        if not js: continue
        iid = js['data']['id']
        for op in js['data']['attributes'].get('uploadOperations', []):
            hdr = {h['name']: h['value'] for h in op.get('requestHeaders', [])}
            c, r = call(op['method'], op['url'], raw=blob[op['offset']:op['offset'] + op['length']], headers=hdr, noauth=True)
            if c >= 300: print('  ✗ 그림 올리기', c, str(r)[:200]); FAIL.append('upload ' + key)
        step(f'  그림 확정 {key} {loc}', call('PATCH', f'/v1/gameCenterAchievementImages/{iid}', {'data': {'type': 'gameCenterAchievementImages', 'id': iid, 'attributes': {
            'uploaded': True}}}))

print('[버전에 Game Center 켜기]')
gv = get_all(f'/v1/gameCenterDetails/{GCD}/gameCenterAppVersions')
print('  버전 목록:', [(g['id'][:8], g['attributes'].get('enabled')) for g in gv])
for g in gv:
    if not g['attributes'].get('enabled'):
        step('버전 Game Center 켜기', call('PATCH', f'/v1/gameCenterAppVersions/{g["id"]}', {'data': {'type': 'gameCenterAppVersions', 'id': g['id'], 'attributes': {'enabled': True}}}))
gv = get_all(f'/v1/gameCenterDetails/{GCD}/gameCenterAppVersions')
print('  켠 뒤:', [(g['id'][:8], g['attributes'].get('enabled')) for g in gv])
vers = get_all(f'/v1/apps/{APP}/appStoreVersions?filter[appStoreState]=PREPARE_FOR_SUBMISSION')
for v in vers:
    code, js = call('GET', f'/v1/appStoreVersions/{v["id"]}/gameCenterAppVersion')
    print('  버전', v['attributes'].get('versionString'), '→ Game Center 연결:', (js.get('data') or {}).get('attributes') if code < 300 else code)

for v in vers:
    code, js = call('GET', f'/v1/appStoreVersions/{v["id"]}/gameCenterAppVersion')
    if code < 300 and js.get('data'): continue
    step('버전 Game Center 만들기', call('POST', '/v1/gameCenterAppVersions', {'data': {'type': 'gameCenterAppVersions', 'relationships': {'appStoreVersion': rel('appStoreVersions', v['id'])}}}))
    code, js = call('GET', f'/v1/appStoreVersions/{v["id"]}/gameCenterAppVersion'); print('  확인:', code, (js.get('data') or {}).get('attributes') if code < 300 else str(js)[:300])

print('끝. 실패:', FAIL if FAIL else '없음')
