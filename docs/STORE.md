# 가게에 내기 (P5, P-14)

낼 곳은 둘이다(11:53 결정, P-14).

| 가게 | 판 | 처음 언어 | 받는 법 |
|---|---|---|---|
| itch.io | 브라우저 판(무료) | 영어(한국어는 고를 수 있음) | `python3 tools/itch_zip.py` → `dist/throne-swap-itch.zip` |
| 스토브인디 | 윈도 PC 판 | 한국어 | 깃허브 액션 "PC 판(윈도) 만들기" 또는 `pack/pc`에서 `npm run pack:win` |

CrazyGames는 하지 않는다. 스토브 SDK 연동(ST1)은 SDK를 받은 뒤에 한다.

## 1. itch 판(브라우저)

- 만들기: 저장소 맨 위에서 `python3 tools/itch_zip.py` (처음 언어 한국어로 만들려면 `--lang ko`). 처음 켤 때 언어 고르기 화면에서 English가 미리 골라져 있고, 한국어도 고를 수 있다. 설정의 "언어 · Language" 줄에서 언제든 바꾼다.
- zip 안: 맨 위에 `index.html`, `art/`(`_orig` 뺌), `fonts/`, `sw.js`, `manifest.webmanifest`, `favicon.ico`, `LICENSE.md`, `THIRD_PARTY_NOTICES.md`. `docs/`, `tools/`, `pack/`은 넣지 않는다.
- 만들 때 스스로 검사한다: 50MB 이하, 파일 1500개 이하, 코드 파일 안에 바깥 주소(http, https)와 `/`로 시작하는 절대 경로가 없을 것. 깃허브 주소와 "아이디로 저장"은 화면에 나오지 않는다.
- 올릴 때 고를 것: Kind of project = HTML, "This file will be played in the browser"에 체크, 화면 크기 1152×648(작은 화면이면 960×540), "Fullscreen button" 켬, "Mobile friendly" 켬(가로).

## 2. 스토브인디 판(윈도 PC)

### 받는 법

1. **깃허브 액션(권장)**: 저장소 → Actions → "PC 판(윈도) 만들기" → Run workflow. 10분쯤 뒤 그 실행 화면 아래 **Artifacts → ThroneSwap-win-x64**를 받는다(zip으로 내려받아짐, 30일 보관). 릴리스는 만들지 않는다.
2. **내 컴퓨터에서**: Node 22를 깔고 `cd pack/pc && npm ci && npm run pack:win` → `dist/pc/ThroneSwap-win-x64.zip`(약 105MB, 풀면 약 230MB).

받은 zip을 풀면 `ThroneSwap.exe`가 있다. 스토브 스튜디오에 올리는 빌드는 이 폴더 통째다(실행 파일 `ThroneSwap.exe`).

### 이 판의 성질

- Electron 33 껍데기(`pack/pc/`). 창은 1152×648의 배수(화면에 맞는 가장 큰 배수), 메뉴 줄 없음, F11이나 Alt+Enter로 전체 화면.
- 바깥 주소를 하나도 부르지 않는다(껍데기가 http, https, ws를 모두 막고, 크로뮴의 백그라운드 통신도 끈다). 인터넷 없이 돈다.
- 광고 자리는 늘 꺼져 있다(`AD.mode='off'`로 굳힘).
- 창 전체가 게임 화면이다. 위의 제목 줄은 없고, 조작 안내는 타이틀 화면에서만 아래쪽에 겹쳐 보인다. 타이틀의 "진행은 이 PC에 자동 저장돼요"처럼 "이 브라우저"가 "이 PC"로 바뀐다.
- 처음 언어는 한국어(`window.THRONE_BUILD={store:'stove',lang:'ko'}`). 처음 켤 때 언어 고르기 화면에서 한국어가 미리 골라져 있고, 설정의 "언어 · Language" 줄에서 바꿀 수 있다.
- 라이선스 파일: `LICENSE.md`, `THIRD_PARTY_NOTICES.md`, `FONT_LICENSE_OFL.txt`(갈무리 글꼴), Electron의 `LICENSE`, 크로뮴의 `LICENSES.chromium.html`이 zip 맨 위에 있다.

### 세이브

- 자리: `%APPDATA%\ThroneSwap\save.json` (같은 폴더에 크로뮴의 `Local Storage`도 있다).
- 게임은 세이브를 두 곳(기기 저장과 `save.json`)에 같이 쓰고, 켤 때 둘 중 더 멀리 간 쪽을 고른다. 한쪽을 지워도, `save.json`이 깨져도 이어진다.
- `save.json`은 임시 파일(`save.json.tmp`)에 다 쓴 뒤 이름을 바꿔 넣는다. 쓰다가 꺼져도 깨진 파일이 남지 않는다.
- 창을 닫을 때 마지막으로 한 번 저장한다.
- 설정의 "세이브 내보내기/가져오기"(V7)로 웹 판과 PC 판 사이에 세이브를 옮길 수 있다.

### 나중에 스팀에 낼 때(Auto-Cloud 값)

| 칸 | 값 |
|---|---|
| Root | `WinAppDataRoaming` |
| Subdirectory | `ThroneSwap` |
| Pattern | `save.json` |
| OS | Windows |
| Recursive | 끔 |
| 바이트 할당 / 파일 수 | 1MB / 1개 |

## 3. 사용자가 할 일

계정, 결제, 계약이 필요한 일이라 Claude가 하지 않았다.

**itch.io**
- [ ] itch.io 계정을 만들고 새 프로젝트 페이지를 만든다(HTML, 브라우저에서 플레이).
- [ ] `dist/throne-swap-itch.zip`을 올리고 위 1절의 칸을 고른다.
- [ ] 값을 정한다: 무료, 또는 "No payments"/"Donate"(후원을 받으려면 itch의 결제(Payout) 설정과 세금 정보 입력(tax interview)이 필요하다).
- [ ] 소개 글, 커버 그림(630×500), 스크린샷을 넣는다(받아 둔 홍보 꾸러미에 있다).

**스토브인디**
- [ ] 스토브 계정을 만들고 STOVE Studio에서 출시 전 등록(Sign up for Pre-launch)을 한다.
- [ ] 팀 정보를 넣는다(팀 이름은 스튜디오 안에서만 보이고, 출시 때 개발사 이름은 따로 정할 수 있다).
- [ ] 계약과 정산 정보를 넣는다(스튜디오가 안내하는 서류).
- [ ] 등급 분류: 스토브가 안내하는 절차(게임물관리위원회 등급 분류 등)를 확인하고 받는다.
- [ ] 위 2절대로 받은 PC 판 폴더를 스튜디오에 빌드로 올리고, 실행 파일을 `ThroneSwap.exe`로 지정한다.
- [ ] 가게 페이지(한국어 소개, 스크린샷, 영상)를 채운다.
- [ ] 스토브 SDK를 받으면 알려 준다(ST1: 로그인과 세이브 연동은 그 뒤에 한다).

**둘 다**
- [ ] `LICENSE.md`를 그대로 둘지(지금: "© 2026 클로드맨. All rights reserved.") 정한다.
- [ ] 깃허브 저장소를 공개로 둘지 비공개로 돌릴지 정한다. 비공개로 돌리면 깃허브 페이지(웹 판)와 액션의 무료 사용량이 달라질 수 있다.
- [ ] 돈을 받는다면 사업자 등록과 세금 신고를 알아본다.
- [ ] 광고를 붙일 때가 오면 간격(`AD.every`, `AD.gapSec`, `AD.minStage`)을 정한다(지금은 꺼져 있다).
- [ ] 영어 크레딧에 쓸 닉네임(영문 표기)을 정한다(L2).
