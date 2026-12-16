# 심사 메모 (App Store Connect "앱 심사 정보 → 메모"에 붙여 넣기)

아래 영어 본문을 그대로 붙여 넣고, `<REVIEW_CODE>` 자리에는 서버 `.env`의 `REVIEW_CODE` 값을 **직접** 넣습니다.
이 저장소에는 실제 코드를 적지 않습니다.

---

Monstuff (찍몬 in Korea) is a casual game: take a photo of any everyday object and AI turns it into a monster you collect, level up, evolve and battle in auto-battles.

No account or login is required. An internet connection is needed to wake a monster; if the connection is slow, the app keeps retrying and shows a "Try again" button.

How to test
1. Open Settings: on the Home screen, tap the gear icon (top right of the tool row, next to the sound icon). Tap "Enter a coupon" and enter `<REVIEW_CODE>`. This removes the daily free-photo limit (3 on the first day, then 1 per day, plus 1 more for finishing today's missions) so you can test freely.
2. Back on Home, tap "Snap something new". The first time, a consent screen explains that the photo is sent to our server and the AI provider fal.ai (USA), which uses Google Gemini (object recognition) and Krea (image generation). Tap "Agree and snap".
3. Photograph any household object (a cup, a remote, a shoe). The monster appears in about 30 seconds; a progress bar and changing messages are shown while it wakes up.
4. "Save & share the wake-up video" exports a 5-second video through the share sheet.
5. Coins, Explore (Home Quest) and Dex tabs work with any monster. On the Coins tab, monsters earn coins automatically (also while the app is closed, up to 8 hours). Coins are only earned by playing and cannot be bought with real money; they are spent to level up monsters and to expand the workplace. Coins never pay for photo/AI generation. Tap a monster in the Dex to see details and to start a battle. New monsters start at Lv.1. Two-stage monsters can evolve at Lv.10, and three-stage monsters at Lv.10 and Lv.20 (tap a monster in the Dex, then "Evolve"). Max level is Lv.30.
6. Friend battle (optional): on the Explore tab, tap "Friend battle". Players can create a 6-character code, and a friend who enters it can fight the creator's lead monster in an automatic battle. Only the lead monster's name, level, stats and moves are shared; no photo, no chat, no free text. The code can be replaced at any time ("Get a new code"), and friends can be removed from the list.

User-generated / AI content safeguards (Guideline 1.2, 5.1.2)
- Photos showing people, faces, inappropriate content or famous characters are rejected and deleted.
- Every AI image can be reported from the Dex (tap a monster → "Report image"). Reported images are hidden immediately and reviewed within 24 hours.
- Any monster can be removed ("Release").
- Settings → "Delete all my data" deletes all data on the device and on our server, including the friend code.
- Photos are deleted from our server right after the monster is made and are never used for AI training.

Privacy policy and terms are in Settings and at the URLs in App Store Connect.
The App shows optional rewarded video ads (Google AdMob) only when the player taps a button (to get 1 extra free snap, double XP after a win, 2x coin income for 5 minutes, or double the coins earned while away). There are no banner or interstitial ads, no ads during battles, and no tracking prompt; ads are non-personalized unless the player consents where required. No third-party analytics.
Odds for random elements (evolution line, legendary) are disclosed in-app under Settings → "Odds" and no loot boxes are sold.

---

## 제출 전 확인
- [ ] 서버 `.env`에 `REVIEW_CODE` 설정 후 서비스 재시작
- [ ] 개인정보처리방침 URL: `https://<서버 주소>/privacy.html`, 영어 `privacy_en.html`
- [ ] 연령 등급 설문: AI 생성 콘텐츠 있음, 사용자 콘텐츠 없음(공유 기능 없음), 폭력은 "가벼운 만화 폭력"
- [ ] 앱 개인정보(영양 성분표): 사진 또는 비디오, 기타 사용자 콘텐츠 → "앱 기능", 사용자와 연결 안 됨, 추적 안 함
- [ ] 앱 개인정보에 광고(AdMob) 반영: 기기 ID(앱 기능, 제3자 광고), 대략적인 위치(제3자 광고, 분석), 제품 상호작용·광고 데이터(제3자 광고, 분석), 비정상 종료·성능·기타 진단 데이터(앱 기능, 분석). 광고 쪽은 사용자와 연결, 추적 안 함(추적 허용 요청 화면을 띄우지 않음)
- [ ] 중국 본토 판매 제외(AI 생성 콘텐츠 신고 대상)
