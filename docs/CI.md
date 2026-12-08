# 찍몬(Monstuff) 빌드·출시 설정 (GitHub Actions)

맥북 없이 GitHub의 클라우드 맥·리눅스 서버가 앱을 만들어 스토어에 올립니다. 레시팝과 같은 방식입니다.

- 번들 ID / 패키지 이름: `com.mrbyun.monstuff`
- 홈 화면 이름: 한국어 폰은 **찍몬**, 그 밖의 언어는 **Monstuff**
- 비밀 값(키, ID, 비밀번호)은 채팅·문서·코드에 적지 않습니다. 저장소 **Settings → Secrets and variables → Actions**에만 넣습니다.

## 1. iOS (TestFlight)

### 1-1. 비밀 값 4개 — 레시팝 저장소와 같은 값
https://github.com/mrbyun-bot/monstuff/settings/secrets/actions/new 에서 하나씩 넣습니다.

| 이름 | 내용 |
|---|---|
| ASC_KEY_ID | App Store Connect API 키 ID |
| ASC_ISSUER_ID | 발급자 ID |
| ASC_KEY_P8 | AuthKey_XXXX.p8 파일 내용 전체 |
| TEAM_ID | 개발자 팀 ID (10자리) |

### 1-2. 번들 ID 등록 (자동)
Actions → **asc-setup** → Run workflow. 번들 ID를 등록하고 앱 기록이 있는지 알려 줍니다.

### 1-3. App Store Connect에 앱 만들기 (처음 한 번, 손으로)
https://appstoreconnect.apple.com/apps → `+` → 새로운 앱
- 플랫폼 iOS, 이름 **Monstuff** (한국어 현지화 이름은 나중에 **찍몬**으로 추가), 기본 언어 한국어, 번들 ID `com.mrbyun.monstuff`, SKU `monstuff`

### 1-4. 빌드 올리기
Actions → **ios-testflight** → Run workflow. 10~30분 뒤 TestFlight에 빌드가 보입니다.

## 2. Android

### 2-1. 업로드 키 만들기 (처음 한 번, GitHub가 자동으로)
1. https://github.com/settings/personal-access-tokens/new
   - Token name `monstuff-secrets`, Expiration 7 days, Repository access **Only select repositories → monstuff**
   - Repository permissions → **Secrets: Read and write** → Generate token → 복사
2. https://github.com/mrbyun-bot/monstuff/settings/secrets/actions/new 에서 Name `GH_SECRETS_TOKEN`, Secret에 붙여 넣기
3. Actions → **android-keystore** → Run workflow (키 4개가 Secrets에 자동 저장됨)

### 2-2. 빌드
Actions → **android-build** → Run workflow → 끝나면 Artifacts → **monstuff-aab** 내려받기

### 2-3. Play Console (처음 한 번, 손으로)
https://play.google.com/console → 앱 만들기(이름 찍몬, 기본 언어 한국어, 게임, 무료) → 테스트 → 비공개 테스트에 .aab를 손으로 한 번 올립니다.
개인 개발자 계정은 테스터 12명이 14일 동안 참여해야 프로덕션 신청이 됩니다.
