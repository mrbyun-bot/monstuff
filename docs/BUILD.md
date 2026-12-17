# 찍몬 앱 만들기부터 심사 제출까지 (도구와 방법)

공유용 문서입니다. 비밀 값(키, 비밀번호, AdMob ID)은 적지 않았고, 저장소의 Settings → Secrets and variables → Actions에만 있습니다.

## 0. 한눈에 보기

| 단계 | 쓰는 도구 | 어디서 실행 | 결과 |
|---|---|---|---|
| 앱 만들기 | 웹 한 파일(`www/index.html`), Capacitor | 로컬 | 웹 게임 |
| iOS 빌드와 TestFlight 업로드 | GitHub Actions, `xcodebuild`, App Store Connect API 키 | GitHub의 맥 서버 | TestFlight 빌드 |
| 안드로이드 빌드 | GitHub Actions, Gradle | GitHub의 리눅스 서버 | 서명된 `.aab` |
| 스토어 설정과 심사 제출 | App Store Connect API(JWT), 웹 화면 | GitHub Actions와 사람 | 심사 대기 |

맥북, Xcode 설치, 안드로이드 스튜디오 없이 전부 GitHub 서버에서 만듭니다. 빌드는 사람이 Actions를 손으로 실행해야 시작합니다. 푸시만으로는 시작하지 않습니다.

## 1. 앱 구조

- 저장소: `mrbyun-bot/monstuff`(공개), 브랜치 `main`. 번들 ID와 패키지 이름은 `com.mrbyun.monstuff`.
- 게임 본체는 `www/index.html` 한 파일입니다. 이것을 **Capacitor**가 iOS와 안드로이드 앱으로 감쌉니다.
- 네이티브 기능은 플러그인으로 붙입니다: 광고 `@capacitor-community/admob`, 파일 `@capacitor/filesystem`, 공유 `@capacitor/share`, 진동 `@capacitor/haptics`, 앱 안 브라우저 `@capacitor/browser`.
- 게임센터는 맞는 플러그인이 없어서 직접 쓴 Swift 파일(`tools/native/GameCenterPlugin.swift`)을 빌드 중에 붙입니다.
- `ios/`와 `android/` 폴더는 저장소에 없습니다. 빌드할 때마다 `npx cap add ios`와 `npx cap add android`로 새로 만들고, 필요한 수정(권한, 소리 설정, 게임센터, 이름, 아이콘)을 스크립트로 덧입힙니다.
- 몬스터를 만드는 서버는 별도 비공개 저장소이고, 앱 빌드와 관계없습니다.

## 2. iOS 빌드와 TestFlight 올리기

### 쓰는 도구
- GitHub Actions의 맥 서버(`macos-26`), `xcodebuild`(Archive와 올리기), Capacitor CLI, `@capacitor/assets`(아이콘과 시작 화면 생성), Ruby `xcodeproj`(언어별 이름, 개인정보 선언 파일을 프로젝트에 넣음)
- **App Store Connect API 키**로 서명과 업로드를 모두 합니다. 인증서나 프로비저닝 파일을 직접 만들 필요가 없습니다(`-allowProvisioningUpdates`와 자동 서명).

### 처음 한 번만
1. 비밀 값 4개를 저장소 Secrets에 넣습니다: `ASC_KEY_ID`, `ASC_ISSUER_ID`, `ASC_KEY_P8`(키 파일 내용 전체), `TEAM_ID`. App Store Connect에서 만든 API 키 정보입니다. 채팅과 문서에 붙여 넣지 않습니다.
2. Actions → `asc-setup` 실행. 번들 ID를 등록하고 앱 기록이 있는지 알려 줍니다.
3. App Store Connect(웹)에서 앱을 새로 만듭니다: 플랫폼 iOS, 이름 찍몬, 기본 언어 한국어, 번들 ID `com.mrbyun.monstuff`, SKU `monstuff`. 이 단계는 손으로 해야 합니다.
4. 게임센터를 쓰면 Actions → `ios-gamecenter`를 한 번 실행합니다(리더보드와 업적을 API로 등록).

### 빌드해서 TestFlight에 올리기
Actions → `ios-testflight` → Run workflow. 입력값:

| 입력 | 설명 |
|---|---|
| version | 스토어에 보이는 버전. 예: `1.0.0` |
| real_ads | 끄면 구글 시험 광고, 켜면 실제 AdMob ID. 시험 빌드는 끄고, 심사 제출용만 켭니다 |
| runner | 맥 러너 이미지. `macos-26`을 고르세요. 기본값 `xcode-27`은 서버 배정을 못 받아 15분 넘게 멈춘 적이 있습니다 |

명령으로 실행하기:

```
gh api -X POST repos/mrbyun-bot/monstuff/actions/workflows/ios-testflight.yml/dispatches \
  -f ref=main -f 'inputs[runner]=macos-26'
gh api repos/mrbyun-bot/monstuff/actions/runs?per_page=3 --jq '.workflow_runs[]|"\(.id) \(.status) \(.conclusion)"'
```

워크플로 안에서 일어나는 일(순서):
1. `npm install` 후 `npx cap add ios`와 `npx cap sync ios`로 iOS 프로젝트를 만듭니다.
2. 무음 스위치가 켜져 있어도 소리가 나도록 `AppDelegate.swift`를 고칩니다. 게임센터 코드를 붙이고, 권한 파일(`App.entitlements`)과 `Info.plist`(이름, 카메라와 사진 권한, 암호화 신고, 세로 고정)를 채웁니다. 고친 곳이 실제로 적용됐는지 `grep`으로 확인하고, 안 됐으면 빌드를 멈춥니다.
3. 아이콘과 시작 화면을 만들고, 언어별 이름과 개인정보 선언 파일을 넣습니다.
4. `xcodebuild archive`로 Release 빌드를 만듭니다. 빌드 번호는 `100 + 실행 번호`로 자동 증가합니다.
5. `xcodebuild -exportArchive`가 `ExportOptions.plist`(방식 `app-store-connect`, 목적지 `upload`)로 **그 자리에서 App Store Connect에 업로드**합니다. 일시 오류는 90초 간격으로 최대 3번 다시 시도합니다.
6. 끝나면 키 파일을 지우고, 비밀 값이 없는 로그만 남깁니다.

끝나고 10분에서 30분 뒤 App Store Connect의 TestFlight 탭에 빌드가 나타납니다. 처음 올린 빌드는 수출 규정(암호화) 질문에 한 번 답해야 합니다. 이미 `Info.plist`에 암호화 신고를 넣어 두었습니다.

TestFlight로 시험하려면: App Store Connect → 사용자 및 액세스 → 내부 테스터에 애플 계정을 넣고, 아이폰에 TestFlight 앱을 설치해 초대를 수락합니다. **소리, 카메라, 광고, 게임센터 로그인, 공유 창은 실제 아이폰에서만 확인됩니다.** 컴퓨터 시험으로 된다고 말하지 마세요.

### 막혔을 때
| 증상 | 해결 |
|---|---|
| 15분 넘게 시작하지 않음 | 취소(`gh run cancel <번호> -R mrbyun-bot/monstuff`)하고 `macos-26`으로 다시 실행 |
| 워크플로는 성공인데 TestFlight에 빌드가 없음 | 올리기 단계 로그를 확인. 처리에 몇 분 더 걸리기도 함 |
| GitHub 조회 명령이 막힘 | 이 환경은 GraphQL이 막혀 있어 `gh api`로 REST 주소를 직접 부름 |

## 3. 안드로이드 빌드

### 쓰는 도구
- GitHub Actions의 리눅스 서버, Capacitor CLI, Gradle(`bundleRelease`), 업로드 키 서명

### 처음 한 번만 (업로드 키 만들기)
1. GitHub 개인 토큰을 만듭니다: 이름 `monstuff-secrets`, 만료 7일, 저장소는 `monstuff` 하나만, 권한은 Secrets 읽기와 쓰기.
2. 저장소 Secrets에 이름 `GH_SECRETS_TOKEN`으로 넣습니다. 사람이 직접 넣어야 합니다.
3. Actions → `android-keystore` 실행. 서명 키 4개(`ANDROID_KEYSTORE_B64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD`)가 Secrets에 자동 저장됩니다. **`overwrite`는 Play에 한 번 올린 뒤에는 켜지 마세요.** 키가 바뀌면 업데이트를 올릴 수 없습니다.

### 빌드
Actions → `android-build` → Run workflow(입력 `version`). 끝나면 Artifacts의 `monstuff-aab`에서 서명된 `app-release.aab`를 내려받습니다. `versionCode`는 실행 번호로 자동 증가합니다.

```
gh api -X POST repos/mrbyun-bot/monstuff/actions/workflows/android-build.yml/dispatches \
  -f ref=main -f 'inputs[version]=1.0.0'
```

### Play Console에 올리기
- 자동 업로드가 없습니다. 내려받은 `.aab`를 Play Console(웹)의 비공개 테스트 트랙에 손으로 올립니다.
- 개인 개발자 계정은 테스터 12명이 14일 동안 참여해야 프로덕션 신청이 됩니다. 조직 계정으로 바꾸면 이 조건이 없어서 전환을 진행 중입니다.
- 지금 안드로이드 빌드에는 AdMob이 연결돼 있지 않습니다.

## 4. 심사 제출 (App Store)

이 부분은 먼저 출시한 앱 Recipop에서 검증한 순서입니다. 찍몬은 아직 심사 제출 전입니다.

### 쓰는 도구
- App Store Connect API(JWT ES256으로 서명한 토큰). 사용자와 같은 API 키를 GitHub Actions에서 호출합니다. 이 환경의 브라우저는 appstoreconnect.apple.com에 접속이 안 될 수 있어서 API로 하는 쪽이 안정적입니다.
- 웹 화면은 API로 안 되는 단계에만 씁니다.

### 순서
1. **빌드 준비**: `real_ads`를 켜고 버전 `1.0.0`, `runner`는 `macos-26`으로 `ios-testflight`를 실행합니다. 실제 광고 ID가 들어갔는지 확인합니다(심사 때 시험 광고가 나가면 안 됩니다).
2. **TestFlight 확인**: 빌드가 처리 완료 상태인지 보고, 아이폰에서 직접 한 번 돌려 봅니다.
3. **스토어 정보**: 이름, 부제, 설명, 키워드, 스크린샷, 개인정보 처리방침 주소, 연령 등급, 앱 개인정보 보호 응답을 채웁니다(문구는 `docs/STORE-LISTING.md`).
4. **콘텐츠 권한 신고**: API에서 `contentRightsDeclaration`을 `DOES_NOT_USE_THIRD_PARTY_CONTENT`로 설정합니다. 빠지면 제출이 조용히 실패합니다.
5. **중국 본토 제외**: `territoryAvailabilities`를 고쳐 중국 본토 판매를 끕니다. 포함하면 중국 전용 규정 항목이 제출을 막습니다.
6. **심사 정보**: 심사 메모(`docs/REVIEW-NOTES.md`)를 붙이고, 실행 영상을 첨부합니다. 심사 반려는 영상이 없어서 나는 경우가 많았습니다. 심사용 쿠폰 코드는 서버 환경 파일의 `REVIEW_CODE` 값을 사람이 직접 넣습니다. 저장소에는 자리표시자만 둡니다.
7. **빌드 붙이기**: 버전 화면에서 TestFlight 빌드를 선택합니다. 인앱 결제 상품이 있으면 첫 상품은 API가 아니라 웹에서 "심사에 추가"로 앱 버전과 같은 제출 초안에 넣습니다.
8. **제출 직전에서 멈춤**: 초안에 앱 버전이 보이면 거기서 멈춥니다. **마지막 "심사를 위해 제출" 버튼은 사람이 직접 누릅니다.**
9. 이미 제출한 것을 고쳐야 하면 제출을 취소해 `PREPARE_FOR_SUBMISSION` 상태가 된 것을 확인한 뒤 새 초안을 만듭니다.

### 제출 전에 확인할 것
- 애플이 요구하는 Xcode 버전이 지금 쓰는 러너와 맞는지(오래된 이미지는 업로드를 거부당합니다).
- 유료 앱 계약, 세금, 은행 정보가 활성 상태인지(앱 내 결제와 광고 수익에 필요).
- 개인정보 처리방침과 이용약관 주소가 열리는지(`https://monstuff.mrbyun.dev/privacy.html`).
- 연령 등급, 얼굴 사진 처리와 신고·삭제 기능 안내가 심사 메모에 있는지.
