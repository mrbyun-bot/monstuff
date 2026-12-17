# 찍몬 빌드 방법 (iOS, 안드로이드)

이 문서는 다른 사람이나 다른 AI 세션에 그대로 공유하려고 쓴 것입니다. 비밀 값(키, 비밀번호, AdMob ID)은 어디에도 적지 않았고, 저장소의 Settings → Secrets and variables → Actions에만 있습니다.

- 저장소: `mrbyun-bot/monstuff` (공개). 브랜치 `main`
- 번들 ID와 패키지 이름: `com.mrbyun.monstuff`
- 앱 구조: `www/index.html` 한 파일로 된 웹 게임을 Capacitor로 감싸서 앱으로 만듭니다. 맥북이나 안드로이드 스튜디오 없이 GitHub의 서버가 빌드합니다.
- 서버(몬스터 생성)는 별도 비공개 저장소 `snapbeast`이고, 앱 빌드와 관계없습니다.

## 1. 공통 순서

1. `www/` 안의 파일을 고치고 `main`에 올립니다(push).
2. 아래 빌드 워크플로를 손으로 실행합니다. push만으로는 빌드되지 않습니다.
3. 끝나면 결과를 확인합니다. 워크플로가 "성공"이어도 올리기 단계가 실패했을 수 있으니, 로그와 스토어 화면에서 빌드가 보이는지 꼭 봅니다.

실행과 확인은 웹(저장소 → Actions)에서 해도 되고, `gh` 명령으로 해도 됩니다.

## 2. iOS (TestFlight)

### 처음 한 번만 필요한 것
- 비밀 값 4개: `ASC_KEY_ID`, `ASC_ISSUER_ID`, `ASC_KEY_P8`, `TEAM_ID`. App Store Connect API 키와 개발자 팀 정보입니다. 값은 채팅이나 문서에 붙여 넣지 않습니다.
- 번들 ID 등록: Actions → `asc-setup` 실행
- App Store Connect에서 앱 기록 만들기(이름 찍몬, 기본 언어 한국어, 번들 ID `com.mrbyun.monstuff`, SKU `monstuff`)
- 게임센터를 쓰려면 Actions → `ios-gamecenter` 한 번 실행(리더보드, 업적 등록)

### 빌드 올리기
Actions → `ios-testflight` → Run workflow. 입력값은 세 가지입니다.

| 입력 | 설명 |
|---|---|
| version | 스토어에 보이는 버전. 예: `1.0.0` |
| real_ads | 끄면 구글 시험 광고, 켜면 실제 AdMob ID. TestFlight 시험용은 끄고, 심사 제출용만 켭니다 |
| runner | 맥 러너 이미지. **`macos-26`을 고르세요.** 기본값 `xcode-27`은 12월 17일에 두 번 15분 넘게 서버를 배정받지 못해 취소됐습니다 |

명령으로 실행하기:

```
gh api -X POST repos/mrbyun-bot/monstuff/actions/workflows/ios-testflight.yml/dispatches \
  -f ref=main -f 'inputs[runner]=macos-26'
```

진행 확인:

```
gh api repos/mrbyun-bot/monstuff/actions/runs?per_page=3 --jq '.workflow_runs[]|"\(.id) \(.status) \(.conclusion)"'
gh run view <실행번호> -R mrbyun-bot/monstuff --json status,conclusion
```

### 알아둘 것
- 빌드 번호는 `100 + 실행 번호`로 자동으로 올라갑니다. 같은 번호를 두 번 올릴 수 없으니 손으로 건드릴 필요가 없습니다.
- 소요 시간은 보통 10분에서 30분입니다. 끝난 뒤 TestFlight에 빌드가 나타나기까지 몇 분 더 걸립니다.
- 같은 워크플로는 동시에 하나만 돌아갑니다. 새로 시작하면 앞선 것은 기다립니다. 필요 없는 것은 `gh run cancel <번호> -R mrbyun-bot/monstuff`로 취소합니다.
- 맥 러너 이미지는 시간이 지나면 애플이 요구하는 Xcode 버전과 어긋날 수 있습니다. **최종 심사 제출 전에 애플이 요구하는 Xcode 버전을 다시 확인하세요.**
- 이 빌드는 아이폰 실제 기기에서만 확인할 수 있는 것(소리, 카메라, 광고, 게임센터 로그인, 공유 창)이 많습니다. 컴퓨터에서 시험했다고 아이폰에서 된다고 말하지 마세요. 시험은 TestFlight 앱으로 합니다.

## 3. 안드로이드 (.aab)

### 처음 한 번만 필요한 것
업로드 키를 만들어 두어야 합니다. 비밀 값 4개(`ANDROID_KEYSTORE_B64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD`)가 `android-keystore` 워크플로로 자동 저장됩니다.

1. GitHub 개인 토큰 만들기: Token name `monstuff-secrets`, Expiration 7 days, Repository access는 `monstuff` 하나만, Repository permissions → Secrets를 Read and write로 합니다.
2. 만든 토큰을 저장소 Secrets에 이름 `GH_SECRETS_TOKEN`으로 넣습니다. 이 값은 사람이 직접 넣어야 합니다.
3. Actions → `android-keystore` 실행. 키가 이미 있으면 새로 만들지 않습니다. **`overwrite`는 Play 스토어에 한 번 올린 뒤에는 켜지 마세요.** 키가 바뀌면 업데이트를 올릴 수 없습니다.

### 빌드하기
Actions → `android-build` → Run workflow. 입력은 `version` 하나입니다.

명령으로 실행하기:

```
gh api -X POST repos/mrbyun-bot/monstuff/actions/workflows/android-build.yml/dispatches \
  -f ref=main -f 'inputs[version]=1.0.0'
```

끝나면 실행 화면 아래 Artifacts의 `monstuff-aab`를 내려받습니다. 서명된 `app-release.aab` 파일이 들어 있습니다. 빌드 번호(`versionCode`)는 실행 번호로 자동으로 올라갑니다.

### Play Console에 올리기
- 지금은 자동 업로드가 없고, 내려받은 `.aab`를 Play Console의 비공개 테스트에 손으로 올립니다.
- 개인 개발자 계정은 테스터 12명이 14일 동안 참여해야 프로덕션 신청이 됩니다. 조직 계정으로 바꾸면 이 조건이 없습니다(전환 진행 중).
- 안드로이드 빌드에는 AdMob 연결이 아직 없습니다. 광고와 인앱 결제는 iOS 쪽만 연결되어 있습니다.

## 4. 앱을 고쳤을 때 확인 순서

1. 컴퓨터에서 `www/` 폴더를 간단한 웹 서버로 열어 휴대폰 크기 화면으로 확인합니다.
2. `main`에 올립니다.
3. iOS와 안드로이드를 각각 실행합니다.
4. 성공하면 TestFlight 또는 Play 테스트 트랙에서 실제 기기로 확인합니다.

## 5. 막혔을 때

| 증상 | 원인과 해결 |
|---|---|
| iOS 빌드가 15분 넘게 시작하지 않음 | 러너를 배정받지 못한 것입니다. 취소하고 `runner`를 `macos-26`으로 바꿔 다시 실행합니다 |
| 워크플로는 성공인데 TestFlight에 빌드가 없음 | 올리기 단계 로그를 확인합니다. 처리에 몇 분 걸리기도 합니다 |
| 안드로이드 서명 오류 | `android-keystore`로 키가 만들어졌는지, Secrets 4개가 있는지 확인합니다 |
| GitHub의 목록 조회가 막힘 | 이 환경에서는 GraphQL이 막혀 있습니다. `gh api`로 REST 주소를 직접 부릅니다 |

## 6. 심사 제출 전

- iOS는 `real_ads`를 켜고 버전 `1.0.0`으로 빌드합니다. 심사 메모에 쓰는 심사용 코드는 서버의 환경 파일에만 있고, 저장소에는 자리표시자만 둡니다.
- 심사 제출의 마지막 버튼은 사람이 직접 누릅니다. 빌드를 붙이고 스토어 글과 스크린샷, 심사용 실행 영상까지 준비한 뒤 멈춥니다.
