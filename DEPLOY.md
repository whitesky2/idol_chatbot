# 19일차 과제 01 바이브코딩 버추얼 아이돌 챗봇 배포와 CD

어제 테스트와 CI 를 붙인 `idol-chatbot` 저장소의 챗봇을 nginx 뒤에 두어 내 VM 에 쇼핑몰과 함께 배포하고, main 에 병합하면 자동으로 다시 배포되게 합니다. 이때 GitHub Actions 가 만든 이미지를 GHCR(GitHub 의 컨테이너 이미지 저장소)에 올리고 VM 이 받습니다. 이어서 Streamlit 화면을 Next.js 로 새로 만들어 Vercel 에 배포하고, VM 의 챗봇과 통신하게 합니다. 챗봇의 기능은 그대로 둡니다.

<img src="images/deploy.svg" width="720" alt="PR 에서 검사하고 main 에 병합하면 이미지를 빌드해 GHCR 에 올리고 VM 이 받아 실행함. VM 하나에서 쇼핑몰은 80 포트, 챗봇은 8001 포트의 nginx 를 거쳐 챗봇 앱이 응답하고, 회원과 대화는 볼륨에 저장함. 브라우저는 Vercel 의 Next.js 화면에 요청하고, Next.js 서버가 서비스 API 키를 넣어 챗봇에 요청함">

## 01. 요구사항

- **대상 사용자:** 배포한 화면으로 챗봇을 쓰는 팬과 매니저, 챗봇의 코드를 고치는 나
- **해결할 문제:** 챗봇을 내 컴퓨터에서만 쓸 수 있고, 코드를 고칠 때마다 VM 에 손으로 배포해야 합니다
- **핵심 기능:** VM 에 배포, main 에 병합하면 자동 배포, Vercel 에 배포한 Next.js 화면
- **설계 조건:** 쇼핑몰이 실행 중인 VM 을 함께 씁니다. VM 에는 Codex 가 없습니다. 화면은 새 저장소 `idol-front` 에 만듭니다
- **완료 기준:** `idol-chatbot` 의 작은 변경을 PR 로 병합하면 손대지 않아도 VM 의 챗봇에 반영되고, 전에 나눈 대화가 남아 있습니다. Vercel 의 화면에서 로그인해 대화할 수 있습니다

### 필수 확인 항목: 챗봇 서버(1~4단계)

| 확인할 항목 | 기대하는 결과 |
|---|---|
| 실행 | 쇼핑몰은 80 포트, 챗봇은 8001 포트에서 함께 실행됨. 챗봇은 nginx 와 챗봇 앱 두 컨테이너. VM 을 다시 켜도 챗봇이 다시 실행됨 |
| 상태와 버전 | `/health` 와 `/version` 이 서비스 API 키 없이 응답함. `/health` 는 `{"status": "ok"}` 를 돌려줌. `/version` 은 `git_sha`(배포한 commit)와 `deployed_at`(배포한 시각. VM 을 다시 켜도 바뀌지 않음)을 알려 줌 |
| 서비스 API 키 | 서비스 API 키(요청 헤더 `X-API-Key`)가 없는 대화 요청과 매니저 요청은 로그인했어도 401 이고, 모델을 호출하지 않음 |
| 매니저 계정 | 매니저 비밀번호는 `.env` 의 `MANAGER_PASSWORD`. 어제 코드에 적혀 있던 `manager1234` 로는 로그인되지 않음(401) |
| 요청 파일 | `requests.http` 는 API 주소, 서비스 API 키, 매니저 비밀번호를 `.env` 의 `API_URL`, `SERVICE_API_KEY`, `MANAGER_PASSWORD` 에서 읽음. 값은 다른 파일에 적지 않음 |
| 데이터 | 다시 배포해도 회원과 대화가 남음 |
| 사진 부탁 | VM 에 배포한 챗봇에게 사진을 부탁하면 새 사진 없이 답하고, 오류로 끝나지 않음 |
| 배포 | main 에 병합하면 검사를 통과한 뒤 GitHub Actions 가 이미지를 빌드해 GHCR 에 올리고, VM 은 받아서 실행함. PR 에서는 배포하지 않음 |
| 비밀 값 | `.env` 는 GitHub 저장소와 이미지에 없음 |

### 필수 확인 항목: 화면(5단계)

내 컴퓨터의 화면과 Vercel 의 화면에서 모두 확인합니다.

| 확인할 항목 | 기대하는 결과 |
|---|---|
| 팬 화면 | 가입, 로그인, 아이돌 고르기, 아이돌의 프로필 사진과 일정, 지난 대화, 실시간으로 나오는 답, 챗봇이 나에 대해 기억한 것 보기와 지우기, 로그아웃이 됨 |
| 매니저 화면 | 매니저로 로그인했을 때만 일정 등록이 보임. 팬이 일정 등록 요청을 보내면 403 |
| 로그인 유지 | 새로 고침해도 로그인이 유지됨. 로그인이 만료되면(1시간 뒤, 또는 개발자 도구에서 쿠키를 지운 뒤) 대화를 보냈을 때 로그인 화면이 나옴 |
| 키와 토큰 | 브라우저가 받은 코드와 보낸 요청에 서비스 API 키가 없음. 브라우저의 자바스크립트가 로그인 토큰을 읽지 못함 |
| 오류 안내 | VM 에서 챗봇 앱을 멈추면(`docker compose stop app`) 화면에 이유가 나오고, 다시 켜면(`docker compose start app`) 다시 대화할 수 있음 |

## 02. 파일 구조

어제의 `idol-chatbot` 저장소에서 작업합니다. 과제를 마치면 아래 파일이 더해지거나 바뀝니다.

```text
idol-chatbot/
├── README.md             # 어제 과제의 기록. 그대로 둠
├── DEPLOY.md             # 이 안내와 오늘의 기록
├── AGENTS.md             # Codex 가 지킬 규칙(오늘 것으로 바꿈)
├── Dockerfile            # 2단계에서 만듦
├── .dockerignore         # 2단계에서 만듦
├── compose.yaml          # 2단계에서 만듦
├── nginx.conf            # 2단계에서 만듦
├── app/, tests/          # 2단계에서 고침
├── docs/, requests.http  # 2단계에서 고침
├── front/                # 어제의 Streamlit 화면. 5단계에서 지움
├── outputs/              # 화면 캡처
└── .github/workflows/    # 4단계에서 CI 워크플로에 자동 배포를 더함

idol-front/               # 5단계에서 새로 만드는 저장소
├── AGENTS.md             # 화면을 만들 때 Codex 가 지킬 규칙
├── app/                  # 화면과 Next.js 서버의 코드
├── vercel.json           # Vercel 의 배포 지역
└── .env.local            # 챗봇 서버의 주소와 서비스 API 키. 저장소에 올리지 않음
```

## 03. 준비

어제 과제의 PR 이 main 에 병합돼 있어야 합니다. 마치지 못했으면 아래 접힌 안내를 먼저 봅니다.

- [v] 새 자료를 받은 뒤, `idol-chatbot` 의 main 을 최신으로 만들고 새 브랜치 만들기. commit 하지 않은 파일이 있으면 먼저 commit 합니다

  ```bash
  cd ~/sesac/sesac-step3-practice
  uv run 업데이트.py
  cd ~/sesac/idol-chatbot
  git switch main
  git pull
  git switch -c deploy
  ```

- [v] 같은 터미널에서 오늘의 안내와 규칙, 그림 복사하기

  ```bash
  uv run ../sesac-step3-practice/복사.py idol-chatbot
  ```

- [v] VS Code 의 **File > Open Folder** 로 `idol-chatbot` 폴더를 열고, Codex 에서 새 대화 시작하기. 이제부터 이 폴더의 `DEPLOY.md` 에 기록합니다

<details>
<summary>내 컴퓨터에서 쓰는 명령의 뜻</summary>

| 명령 | 하는 일 |
|---|---|
| `git switch main`, `git pull` | main 브랜치로 옮기고, GitHub 의 새 코드를 받음 |
| `git switch -c 브랜치` | 새 브랜치를 만들어 옮김 |
| `git status` | 바뀐 파일과 commit 에 담긴 파일을 봄 |
| `git add .`, `git commit -m "설명"` | 바뀐 파일을 모두 담고, 설명을 붙여 기록 |
| `git push -u origin 브랜치` | 브랜치를 GitHub 에 올림. `-u` 를 한 번 쓴 브랜치는 다음부터 `git push` 만 입력 |
| `uv run uvicorn app.main:app --port 8001` | 챗봇 서버를 8001 포트로 실행 |
| `npx --yes create-next-app@16 이름 --yes --empty` | 이 이름의 폴더를 만들고, 예시 화면이 없는 Next.js 16 프로젝트를 만듦 |
| `npm run dev` | Next.js 개발 서버를 실행 |

</details>

<details>
<summary>어제 과제를 마치지 못했으면</summary>

`start_code` 폴더에는 어제 과제를 마친 상태의 챗봇이 들어 있습니다. 내 상태에 맞는 순서를 고릅니다.

**`idol-chatbot` 의 main 을 GitHub 에 push 한 적이 있으면:** 위의 첫 단계로 브랜치 `deploy` 를 만든 뒤, 내가 만든 코드를 지웁니다. commit 한 파일은 Git 기록에 남아 있습니다.

```bash
rm -r app
rm -r front
rm -r tests
rm -r .github
```

이어서 `start_code` 를 복사하고, 위의 안내와 규칙, 그림 복사 단계로 갑니다.

```bash
uv run ../sesac-step3-practice/복사.py idol-start
```

어제 Rulesets 에서 고른 검사와 이름이 다르면 PR 을 병합할 수 없습니다. PR 을 열어 새 검사가 한 번 실행된 뒤, Rulesets 에서 그 검사로 바꿉니다.

**push 한 적이 없으면:** 위의 첫 단계는 `uv run 업데이트.py` 까지만 실행합니다. 전에 만든 `idol-chatbot` 폴더가 있으면 이름을 `idol-chatbot-old` 로 바꿉니다. GitHub 에 `idol-chatbot` 저장소가 없으면 README 없이 **Public** 으로 만듭니다.

```bash
mkdir ~/sesac/idol-chatbot
cd ~/sesac/idol-chatbot
```

이 폴더에서 위의 `start_code` 복사 명령을 실행한 뒤, 아래 명령을 이어 실행합니다. `사용자이름` 은 내 GitHub 사용자 이름입니다. `git status` 목록에 `.env`, `idol.db`, `photos/` 가 없는지 보고 commit 합니다.

```bash
git init
git branch -M main
git remote add origin https://github.com/사용자이름/idol-chatbot.git
git add .
git status
git commit -m "버추얼 아이돌 챗봇 시작"
git push -u origin main
git switch -c deploy
```

그다음 위의 안내와 규칙, 그림 복사 단계로 갑니다.

</details>

## 04. TODO 정리

1~5단계는 필수입니다. 심화는 선택입니다. 코드 블록 안은 Codex 에게 보낼 말의 예입니다. 복사한 뒤 괄호 부분을 내가 정한 것으로, `사용자이름` 을 내 GitHub 사용자 이름으로 바꿉니다. 모르는 용어나 근거가 없는 선택이 보이면 정하기 전에 Codex 에게 되묻습니다.

실습에서 직접 실행한 배포 명령을 과제에서는 Codex 에게 맡깁니다.

| 맡는 쪽 | 하는 일 |
|---|---|
| Codex | 코드와 설정 파일 작성, commit 과 push, SSH 로 VM 에 접속해 배포하기, CD 워크플로와 배포용 SSH 키 만들기, Vercel 연결과 배포 확인 |
| 나 | 설계 정하기, 계획과 명령을 읽고 승인하기, PR 만들고 병합하기, 비밀 값과 방화벽 규칙을 화면에서 등록하기, 배포한 서비스 확인하기 |

Codex 의 모델은 평소처럼 **GPT-6 Luna High**, 권한은 3일차에 정한 **Full access** 로 둡니다. Full access 여야 Codex 가 VM 에 접속할 수 있습니다.

### 1단계 배포 설계

**목표:** 서비스 API 키를 어느 코드에서 확인할지, 매니저 비밀번호를 어떻게 바꿀지, 데이터를 어디에 저장할지 정합니다.

- [v] Codex 에게 내 설계를 설명하고 보완할 점 묻기
  ```text
  이 버추얼 아이돌 챗봇을 Docker Compose 로 내 VM 에 배포하고 싶어. nginx 와 챗봇 앱 두 컨테이너로 실행하고, 인터넷에서는 8001 포트의 nginx 에만 접속하게 하려고 해.
  대화 요청과 매니저 요청의 서비스 API 키는 (확인할 계층이나 파일)에서 확인하고, 코드에 적힌 매니저 비밀번호는 .env 의 MANAGER_PASSWORD 에서 읽게 바꿀게. 회원과 대화는 다시 배포해도 남도록 (데이터를 저장할 방법)으로 저장할게.
  DEPLOY.md 01절의 "필수 확인 항목: 챗봇 서버" 표와 docs/api-spec.md, app 폴더의 코드를 읽고, 이 설계에 부족한 점이나 보완할 점이 있는지 이유와 함께 알려 줘. 파일은 아직 고치지 마
  ```
- [v] 아래 질문으로 직접 검토하기

  | 검토할 것 | 스스로 답할 질문 |
  |---|---|
  | 서비스 API 키 | 서비스 API 키가 없으면 모델 비용이 드는 요청과 일정을 바꾸는 매니저 요청이 모두 막히는가? |
  | 매니저 비밀번호 | 이미 만들어진 DB 의 매니저 계정도 새 비밀번호로만 로그인되는가? |
  | 저장 | 컨테이너를 지우고 새로 만들어도 남아야 하는 파일을 모두 컨테이너 밖에 저장하는가? |
  | 이미지 | 이미지에 들어가면 안 되는 파일이 빠져 있는가? |
  | 포트 | 밖에서 바로 접속할 수 있는 것은 8001 포트의 nginx 뿐인가? |
  | 앱을 실행하는 사용자 | 관리자 `root` 가 아닌 사용자로 실행하는가? 그 사용자가 데이터와 사진을 저장할 수 있는가? |
  | VM | Codex 가 없는 VM 에서 챗봇에게 사진을 부탁하면 어떻게 되는가? |
  | 보완할 점 | Codex 가 알려 준 보완할 점이 이 과제에 꼭 필요한가? |

- [v] 보완할 점 가운데 반영할 것을 스스로 고르고, 05절의 "1단계"에 적기

### 2단계 배포할 수 있게 고치기

**목표:** 1단계의 설계대로 챗봇의 코드를 고치고, Dockerfile, compose.yaml, nginx.conf 를 만들어 테스트합니다.

- [v] Codex 에게 배포에 필요한 코드와 설정 파일 요청하기. 이미지 이름의 `사용자이름` 은 모두 소문자로 적습니다
  ```text
  DEPLOY.md 05절의 내 설계대로 챗봇을 배포할 수 있게 고치고 싶어. 01절의 서버 확인 항목과 02절의 파일 구조를 따르고, 이미지 이름은 ghcr.io/사용자이름/idol-chatbot 으로 써 줘.
  API 명세와 requests.http 도 맞춰 줘. 로그인한 뒤 서비스 API 키 없이 보내는 대화 요청을 더해 줘.
  구현 계획을 먼저 보여 줘. 내가 승인하면 파일을 고치고, Docker 빌드에서 복사할 파일이 모두 있는지 확인해 줘
  ```
- [v] 계획이 내 설계와 같은지 읽어 보고, 승인해 구현하기
- [v] `Dockerfile`, `.dockerignore`, `compose.yaml`, `nginx.conf` 가 생겼는지 보기. `Dockerfile` 의 `COPY` 에 쓰는 `README.md` 같은 파일은 Git 에 올라가고 Docker 빌드에도 포함돼야 합니다
- [v] Codex 에게 테스트 코드 요청하기
  ```text
  방금 고친 기능을 pytest 로 테스트하고 싶어. 서비스 API 키 없이 보낸 대화 요청과 매니저 요청은 401 로 거절되고, 어제 코드에 적혀 있던 매니저 비밀번호로는 로그인되지 않아야 해. 앱을 껐다 켜도 회원과 대화가 남고, codex 명령이 없는 컴퓨터에서 사진을 부탁해도 챗봇이 답해야 해.
  tests 폴더에 이 테스트를 만드는 구현 계획을 보여 줘
  ```
- [v] 계획을 읽고 승인해 테스트를 만든 뒤, Codex 가 실행한 린트, 포맷, 타입 검사, 테스트가 모두 통과했는지 보기
- [v] Codex 에게 `.env` 에 새 값 더하기 요청하기
  ```text
  .env 에 SERVICE_API_KEY, MANAGER_PASSWORD, API_URL 을 더해 줘. 앞의 두 값은 추측하기 어려운 값으로 새로 만들어, 화면에 출력하지 말고 .env 에 바로 저장해 줘. API_URL 은 http://127.0.0.1:8001 이야
  ```
- [v] 터미널에서 서버를 켜고, `requests.http` 에서 가입, 로그인, 대화, 매니저 로그인이 되는지 보기. 오류가 나오면 터미널의 오류 전체를 Codex 에게 보냅니다. 어제의 Streamlit 화면은 이제 쓰지 않습니다

  ```bash
  uv run uvicorn app.main:app --port 8001
  ```

- [v] Codex 에게 commit 과 push 요청하기
  ```text
  바뀐 파일의 목록을 먼저 보여 줘. 내가 승인하면 commit 하고 deploy 브랜치를 push 해 줘
  ```
- [v] GitHub 에서 PR 을 열고 검사가 통과하는지 보기. PR 은 3단계에서 이 브랜치의 코드가 VM 에서 실행되는지 확인한 뒤 병합합니다

### 3단계 VM 에 첫 배포

**목표:** Codex 가 VM 에 챗봇을 배포하게 하고, 배포 주소로 확인합니다.

- [v] VM 이 중지돼 있으면 시작하고, 방화벽 규칙 만들기. 순서는 사이트 문서 [VM 준비](https://sookmyung-sesac-ai-classroom.vercel.app/docs/guide-vm-setup)의 04절과 같고, 값만 아래처럼 정합니다

  | 항목 | 정할 값 |
  |---|---|
  | 이름 | `allow-idol-8001` |
  | 대상 태그 | `shop` |
  | 소스 IPv4 범위 | `0.0.0.0/0` |
  | 프로토콜과 포트 | TCP `8001` |

- [v] Codex 에게 VM 배포 요청하기. `고정외부IP` 는 `shop-ip` 의 주소입니다
  ```text
  deploy 브랜치의 챗봇을 내 VM 에 배포하고 싶어. VM 에는 ssh -i $HOME/.ssh/shop-vm student@고정외부IP 로 접속하면 돼.
  VM 의 ~/idol-chatbot 폴더에 이 저장소의 deploy 브랜치를 받고, 내 컴퓨터의 .env 를 scp 로 그 폴더에 복사한 뒤, Docker Compose 로 이미지를 빌드해 실행해 줘.
  실행할 명령과 명령마다의 뜻을 먼저 보여 줘. 내가 승인하면 실행하고, 두 컨테이너의 상태와 http://고정외부IP:8001/health 의 응답을 알려 줘. 응답이 오면 내 컴퓨터의 .env 에 있는 API_URL 을 http://고정외부IP:8001 로 바꿔 줘
  ```
- [v] 명령을 읽고 승인하기. 실습 4단계에서 입력한 명령과 비교해 보고, 쇼핑몰의 컨테이너나 폴더를 바꾸는 명령이 있으면 이유를 묻습니다
- [v] `requests.http` 로 배포 주소 확인하기. 배포 주소는 HTTP 라서 비밀번호와 서비스 API 키가 암호화되지 않습니다. 평소에 쓰는 비밀번호로 가입하지 않습니다

  | 확인할 것 | 기대하는 결과 |
  |---|---|
  | `/health` | 200 |
  | `/version` | 200. 두 값은 `unknown` 이어도 됨. 4단계의 자동 배포부터 값이 나옴 |
  | 로그인한 뒤 서비스 API 키 없이 보낸 대화 요청 | 401, `detail` 은 서비스 API 키 안내 |
  | 로그인한 뒤 서비스 API 키를 넣어 보낸 대화 요청 | 200, 아이돌의 답 |
  | 사진을 부탁하는 대화 요청 | 200, 사진 없이 답이 옴(`image_url` 은 `null`) |
  | `MANAGER_PASSWORD` 로 매니저 로그인 | 200 |

- [v] 기대와 다르면 응답을 Codex 에게 보내 VM 의 로그에서 원인을 찾고, 고친 코드를 push 해 VM 에 다시 배포하게 하기
- [v] 모두 맞으면 GitHub 에서 PR 을 병합하고, Codex 에게 main 으로 바꾸기 요청하기
  ```text
  PR 을 병합했어. VM 의 ~/idol-chatbot 을 main 브랜치의 최신 코드로 바꿔 줘. 내 컴퓨터에서도 main 의 최신 코드를 받고, 새 브랜치 idol-cd 를 만들어 줘
  ```
- [v] 05절의 "2단계"와 "3단계" 적기

### 4단계 CD 워크플로 만들기

**목표:** 언제, 무엇을, 어떤 순서로 배포할지 직접 설계하고, main 에 병합하면 자동으로 배포하는 CD 워크플로를 Codex 와 만듭니다.

- [v] 아래 질문에 답해 내 CD 설계를 05절의 "4단계"에 적기

  | 정할 것 | 스스로 답할 질문 |
  |---|---|
  | 실행하는 때 | PR 을 열 때와 main 에 병합할 때 각각 어디까지 실행하는가? 검사가 실패하면 어떻게 되는가? |
  | 이미지 | 어디서 빌드해 어디에 올리는가? 이미지의 태그로 어느 commit 의 코드인지 알 수 있는가? |
  | VM 에서 할 일 | 무엇을 어떤 순서로 실행하는가? `compose.yaml` 이나 `nginx.conf` 가 바뀌면 어떻게 반영하는가? |
  | 확인 | 새 코드가 잘 배포됐는지 무엇으로 확인하는가? |
  | 실패 | 새 컨테이너가 응답하지 않으면 어떻게 하는가? |

- [v] Codex 에게 내 CD 설계를 설명하고 보완할 점 묻기
  ```text
  이 버추얼 아이돌 챗봇을 GitHub Actions 로 내 VM 에 자동 배포하는 CD 워크플로를 만들고 싶어.
  PR 에서는 검사만 하고, main 에 병합한 코드가 검사를 통과했을 때만 배포하려고 해. 이미지는 GitHub Actions 에서 빌드해 GHCR 에 올리고, SSH 로 VM 에 접속해 (VM 에서 할 일)을 차례로 실행하게 할게. 배포한 뒤에는 (확인할 방법)으로 확인하고, 실패하면 (실패했을 때 할 일)을 하게 하려고 해.
  .github/workflows 폴더와 compose.yaml, nginx.conf 를 읽고, 이 설계에 부족한 점이나 보완할 점이 있는지 이유와 함께 알려 줘. 파일은 아직 고치지 마
  ```
- [v] 아래 질문으로 직접 검토하기

  | 검토할 것 | 스스로 답할 질문 |
  |---|---|
  | 보완할 점 | Codex 가 알려 준 것이 이 과제에 꼭 필요한가? |
  | 권한과 비밀 값 | 워크플로에 필요한 권한만 주는가? 접속 정보는 GitHub Secrets 에서만 읽는가? |
  | 데이터 | 다시 배포해도 VM 의 `.env` 와 회원, 대화가 그대로 남는가? |

- [v] 반영할 항목을 고르고 이유를 05절의 "4단계"에 적은 뒤, Codex 에게 CD 워크플로 만들기 요청하기. 반영할 항목이 없으면 첫 문장을 "내 설계대로 할게" 로 바꿉니다
  ```text
  보완할 점 가운데 (고른 항목)을 내 설계에 더할게. VM 의 챗봇 폴더는 ~/idol-chatbot 이고, SSH 접속 정보는 GitHub Secrets 의 VM_HOST, VM_USER, VM_SSH_KEY 에서 읽게 해 줘. 워크플로에 더할 내용을 먼저 보여 주고, 내가 승인하면 파일을 고쳐 줘
  ```
- [v] 워크플로가 내 설계와 같은 조건과 순서로 실행되는지 읽어 보고 승인하기
- [v] Codex 에게 배포용 SSH 키 만들기 요청하기. 쇼핑몰의 개인키는 VM 에서 지웠고, GitHub Secrets 에 넣은 값은 다시 볼 수 없으므로 새로 만듭니다
  ```text
  GitHub Actions 가 VM 에 접속할 때만 쓸 SSH 키를 새로 만들고 싶어. VM 의 ~/.ssh/idol_deploy_key 에 암호 없이 만들고, 공개키는 VM 의 ~/.ssh/authorized_keys 끝에 더해 줘. 개인키의 내용은 출력하지 마.
  실행할 명령과 명령마다의 뜻을 먼저 보여 주고, 내가 승인하면 실행해 줘
  ```
- [v] 명령을 읽고 승인한 뒤, VS Code 의 터미널에서 개인키의 내용 보기. `ssh` 명령 뒤에 큰따옴표로 적은 명령은 VM 에서 실행됩니다

  ```bash
  ssh -i $HOME/.ssh/shop-vm student@고정외부IP "cat ~/.ssh/idol_deploy_key"
  ```

- [v] `idol-chatbot` 저장소의 **Settings > Secrets and variables > Actions** 에서 **New repository secret** 으로 셋 등록하기. 개인키는 Codex 의 대화에 붙여 넣지 않습니다

  | 이름 | 넣을 값 |
  |---|---|
  | `VM_HOST` | VM 의 고정 외부 IP |
  | `VM_USER` | `student` |
  | `VM_SSH_KEY` | 터미널에 나온 개인키 전체(`BEGIN` 줄부터 `END` 줄까지) |

- [v] Codex 에게 commit 과 push 요청하기
  ```text
  바뀐 파일의 목록을 먼저 보여 줘. 내가 승인하면 commit 하고 idol-cd 브랜치를 push 해 줘
  ```
- [ ] GitHub 에서 PR 을 열고, 검사만 실행되고 이미지 올리기와 배포는 건너뛰는지 보기
- [ ] PR 의 검사가 통과하면 병합하고, 저장소의 **Actions** 탭에서 검사, 이미지 올리기, 배포가 차례로 성공하는지 보기. 실패하면 로그의 오류를 Codex 에게 보내 원인을 찾습니다. 파일을 고칠 때는 최신 main 에서 새 브랜치를 만들어 PR 로 병합하고, Secrets 만 고쳤으면 실패한 실행의 화면에서 **Re-run jobs > Re-run failed jobs** 를 누릅니다
- [ ] Codex 에게 배포 결과 확인 요청하기
  ```text
  PR 을 병합했고 GitHub Actions 의 배포가 성공했어. 내 컴퓨터에서 main 의 최신 코드를 받고, http://고정외부IP:8001/version 의 git_sha 가 main 의 마지막 commit 과 같은지 확인해 줘. 같으면 VM 의 개인키 파일 ~/.ssh/idol_deploy_key 도 지워 줘. VM 에서 실행할 명령은 먼저 보여 줘
  ```
- [ ] `requests.http` 에서 다시 로그인하고 나눈 대화를 보는 요청(`/me/messages`)을 보내, 3단계에서 나눈 대화가 남아 있는지 보기. 이번 자동 배포는 컨테이너를 새로 만든 재배포입니다
- [ ] 배포에 성공한 **Actions** 화면과 `/version` 응답을 캡처해 `outputs/` 에 저장하고, 05절의 "4단계" 마저 적기. commit 은 5단계 끝에 합니다

### 5단계 Next.js 화면을 만들어 Vercel 에 배포

**목표:** Streamlit 화면을 Next.js 로 새로 만들고, 내 컴퓨터와 Vercel 의 화면이 VM 의 챗봇과 통신하게 합니다.

- [ ] 내 컴퓨터의 새 터미널에서 Next.js 프로젝트 만들기. `idol-chatbot` 폴더 안이 아니라 `~/sesac` 에서 실행합니다. `node --version` 의 결과는 `v26` 으로 시작하면 됩니다. `create-next-app` 은 기본 파일을 만들고 패키지를 설치하는 명령입니다. 마지막 줄은 Codex 가 따를 규칙 파일을 복사합니다

  ```bash
  cd ~/sesac
  node --version
  npx --yes create-next-app@16 idol-front --yes --empty
  cd idol-front
  uv run ../sesac-step3-practice/복사.py idol-front
  ```

- [ ] GitHub 에서 `idol-front` 저장소를 README 없이 **Public** 으로 만들기
- [ ] VS Code 에서 `idol-front` 폴더를 열고, Codex 의 새 대화에서 코드 올리기와 환경 파일 만들기 요청하기
  ```text
  이 폴더의 코드를 내 GitHub 저장소 https://github.com/사용자이름/idol-front 의 main 에 올리고 싶어. 올릴 파일을 먼저 보여 주고, 내가 승인하면 올려 줘.
  .env.local 에는 ../idol-chatbot/.env 의 API_URL 과 SERVICE_API_KEY 를 옮겨 줘. 값은 출력하지 말고 이 파일은 Git 에 올리지 마
  ```
- [ ] Codex 에게 내 화면 설계를 설명하고 보완할 점 묻기
  ```text
  버추얼 아이돌 챗봇의 화면을 이 폴더에 Next.js 로 새로 만들고 싶어. 전에 쓰던 Streamlit 화면은 ../idol-chatbot/front 에, API 명세는 ../idol-chatbot/docs/api-spec.md 에 있어.
  브라우저는 Next.js 서버에만 요청하고, Next.js 서버가 서비스 API 키를 넣어 VM 의 챗봇에 요청하게 하려고 해. 챗봇의 주소와 서비스 API 키는 환경 변수 API_URL, SERVICE_API_KEY 에서 읽고, 로그인 토큰은 (저장할 곳)에 저장할게.
  두 자료와 ../idol-chatbot/DEPLOY.md 01절의 "필수 확인 항목: 화면" 표를 읽고, 이 설계에 부족한 점이나 보완할 점이 있는지 이유와 함께 알려 줘. 파일은 아직 만들지 마
  ```
- [ ] 아래 질문으로 직접 검토하기

  | 검토할 것 | 스스로 답할 질문 |
  |---|---|
  | 서비스 API 키 | 브라우저로 가는 코드나 응답에 서비스 API 키가 들어가지 않는가? |
  | 로그인 토큰 | 브라우저의 자바스크립트가 읽지 못하면서, 새로 고침해도 로그인이 유지되는 곳에 저장하는가? |
  | 전달하는 요청 | Next.js 서버가 화면에서 쓰는 요청만 챗봇에 전달하는가? |
  | 실시간 답 | 챗봇의 답을 다 모은 뒤가 아니라 받는 대로 화면에 보내는가? |
  | 사진 | `https` 로 연 화면에서 `http` 인 챗봇의 사진이 보이는가? |
  | 보완할 점 | Codex 가 알려 준 보완할 점이 화면 확인 항목에 꼭 필요한가? |

- [ ] 반영할 항목을 골라 `idol-chatbot` 의 `DEPLOY.md` 05절 "5단계"에 적고, 구현 계획 요청하기. 반영할 항목이 없으면 첫 문장을 "내 설계대로 할게" 로 바꿉니다
  ```text
  보완할 점 가운데 (고른 항목)을 내 설계에 더할게. ../idol-chatbot/DEPLOY.md 01절의 "필수 확인 항목: 화면" 표를 모두 만족하는 화면을 만드는 구현 계획을 보여 주고, 내가 승인하면 파일을 만들어 줘
  ```
- [ ] 계획을 읽고 승인해 구현한 뒤, 화면을 켜고 `http://localhost:3000` 에서 01절의 화면 확인 항목 보기. 오류가 나오면 화면과 터미널의 오류를 Codex 에게 보냅니다

  ```bash
  npm run dev
  ```

- [ ] 브라우저의 개발자 도구(F12)에서 **Network** 탭을 열고 대화를 한 번 보내, 요청의 주소가 `localhost:3000` 이고 헤더에 `X-API-Key` 가 없는지 보기. 이어서 **Application** 탭의 **Cookies** 에서 로그인 쿠키를 지우고 대화를 보내, 로그인 화면이 나오는지 보기
- [ ] Vercel 이 새 저장소를 볼 수 있게 하기. [vercel.com/new](https://vercel.com/new) 의 저장소 목록에 `idol-front` 가 없으면 **Adjust GitHub App Permissions** 를 눌러 더합니다. **Import** 는 누르지 않습니다
- [ ] Codex 에게 저장소를 Vercel 프로젝트에 연결해 달라고 요청하기
  ```text
  Vercel MCP 로 내 GitHub 저장소 https://github.com/사용자이름/idol-front 를 Vercel 프로젝트에 연결해 줘. 프로젝트 이름은 소문자로 idol-front-사용자이름 이야. 지금은 연결만 하고 다른 설정은 바꾸지 마. 끝나면 프로젝트가 잘 연결되었는지 확인해서 알려 줘
  ```
  접근 승인 링크를 받으면 실습 6단계처럼 Vercel 에 로그인한 브라우저에서 열고, 같은 Codex 대화에 `승인했습니다` 를 보냅니다.

- [ ] [vercel.com](https://vercel.com) 에서 새 프로젝트를 열고, 왼쪽 메뉴의 **Environment Variables** 에 `.env.local` 의 두 값을 등록하기. 환경은 **Production** 을 고르고 **Save** 를 누릅니다. 서비스 API 키는 Codex 의 대화에 붙여 넣지 않습니다
- [ ] Codex 에게 배포 요청하기
  ```text
  바뀐 파일의 목록을 먼저 보여 줘. 내가 승인하면 commit 하고 main 에 push 한 뒤, Vercel MCP 로 idol-front-사용자이름 프로젝트의 배포가 끝났는지 확인해 줘. 실패했으면 로그에서 찾은 원인을 알려 주고, 코드나 설정은 아직 고치지 마
  ```
- [ ] `https://idol-front-사용자이름.vercel.app` 에서 01절의 화면 확인 항목을 다시 보고, 대화한 화면을 캡처해 `idol-chatbot` 의 `outputs/` 에 저장하기. 화면 주소를 아는 사람은 누구나 가입해 대화할 수 있고, 그만큼 내 Upstage 크레딧을 씁니다
- [ ] VS Code 에서 `idol-chatbot` 폴더를 다시 열고, Codex 에게 Streamlit 화면 지우기 요청하기
  ```text
  Next.js 화면을 새로 만들어서 Streamlit 화면은 이제 쓰지 않아. 최신 main 에서 새 브랜치 deploy-record 를 만들고, front 폴더와 streamlit 패키지를 지운 뒤 테스트가 통과하는지 알려 줘
  ```
- [ ] 05절의 "5단계"를 적고 06절에서 마친 항목을 표시한 뒤, Codex 에게 commit 과 push 요청하기
  ```text
  바뀐 파일의 목록을 먼저 보여 줘. 내가 승인하면 commit 하고 deploy-record 브랜치를 push 해 줘
  ```
- [ ] GitHub 에서 PR 을 열어 병합하고, 자동 배포가 끝나면 배포 주소의 `/version` 에 나온 `git_sha` 가 main 의 마지막 commit 과 같은지 보기

<details>
<summary>5단계에서 자주 나는 오류</summary>

| 보이는 것 | 할 일 |
|---|---|
| PowerShell 에서 `npm.ps1 파일을 로드할 수 없습니다` | `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` 를 실행하고 다시 하기 |
| 화면이 챗봇 서버에 연결하지 못함 | VM 이 켜져 있는지, `API_URL` 이 `http://고정외부IP:8001` 인지 보기 |
| 대화를 보내면 `서비스 API 키가 필요합니다.` 가 나오거나 로그인 화면으로 돌아감 | `SERVICE_API_KEY` 가 VM 의 `.env` 와 같은지 보기 |
| 답이 조금씩 나오지 않고 한꺼번에 나옴 | Codex 에게 Next.js 서버의 코드와 `idol-chatbot` 의 `nginx.conf` 에서 답을 모으는 곳이 있는지 묻기 |
| 환경 변수를 고쳤는데 Vercel 의 화면이 그대로임 | 바꾼 값은 새로 배포할 때 적용됨. commit 을 하나 더 push 하기 |

</details>

### 심화 1 배포 주소의 버전을 자동으로 확인하기

**목표:** 배포가 끝나면 러너가 배포 주소의 `/version` 을 읽어, 이번 commit 이 아니면 job 이 실패하게 합니다.

- [ ] Codex 에게 설계를 설명하고 보완할 점 묻기
  ```text
  배포가 끝난 뒤, GitHub Actions 의 러너가 인터넷에서 배포 주소의 /version 을 읽어 git_sha 가 방금 배포한 commit 과 같은지 확인하게 하고 싶어. 다르면 배포 job 이 실패해야 해. 배포 주소는 GitHub Secrets 의 VM_HOST 와 8001 포트로 만들게.
  .github/workflows 폴더의 워크플로를 읽고, 이 설계에 부족한 점이나 보완할 점이 있는지 이유와 함께 알려 줘. 파일은 아직 고치지 마
  ```
- [ ] 정한 뒤 구현해 PR 로 병합하고, 배포 job 의 로그에서 새 step 의 결과 보기

### 심화 2 multi-stage 빌드로 이미지 줄이기

**목표:** 실행에 필요한 것만 담아 이미지 크기를 줄입니다.

- [ ] 고치기 전에 VM 에서 `docker images` 를 실행해 챗봇 이미지의 크기 적기
- [ ] Codex 에게 설계를 묻기
  ```text
  Dockerfile 을 multi-stage 빌드로 바꿔 이미지 크기를 줄이고 싶어. 빌드 단계에서 패키지를 설치하고, 실행 단계에는 설치한 가상 환경과 코드만 담으려고 해.
  Dockerfile 과 .dockerignore 를 읽고, 이 설계에 부족한 점이나 보완할 점이 있는지 이유와 함께 알려 줘. 파일은 아직 고치지 마
  ```
- [ ] 구현 계획을 승인해 구현하고 PR 로 병합한 뒤, `docker images` 의 크기와 `/health` 의 응답을 다시 보기

## 05. 기술적 의사결정

단계마다 정한 것을 내 말로 적습니다. 1단계 기록은 브랜치 `deploy` 에서 commit 합니다. 2단계와 3단계 기록, 4단계의 설계는 `idol-cd` 에서 commit 합니다. 4단계의 결과와 5단계 기록은 적어 두었다가 `deploy-record` 에서 commit 합니다. 근거에는 직접 확인한 출력, 로그, 문서 링크를 적습니다.

### 1단계 배포 설계
- 서비스 API 키를 확인하는 코드의 위치와 이유: FastAPI 요청 의존성에서 `X-API-Key`를 확인하고, 대화 생성·스트리밍과 매니저 요청에 적용한다. 로그인 여부와 매니저 역할을 확인하기 전에 키를 검사해 키가 없는 요청은 모델을 호출하거나 일정을 바꾸지 못하게 한다. `/health`와 `/version`은 상태 확인을 위해 키 검사에서 제외한다.
- 매니저 비밀번호: 코드에 고정하지 않고 `.env`의 `MANAGER_PASSWORD`에서 읽는다. 영속 DB에 기존 매니저 계정이 있어도 새 설정이 적용되도록 시작 시 계정 비밀번호 해시를 동기화하고, 재배포 후 이전 기본 비밀번호로 로그인되지 않는지 확인한다.
- 데이터를 저장하는 방법과 이유: 회원·대화·메모·일정이 들어 있는 SQLite DB와 생성 사진 디렉터리를 같은 영속 Docker 볼륨에 저장한다. 앱 컨테이너를 다시 만들거나 이미지를 갱신해도 DB와 사진 파일이 남아 대화 기록과 사진 링크를 유지할 수 있다.
- 이미지와 앱 사용자: Docker 이미지에는 `.env`, SQLite DB, 생성 사진을 복사하지 않는다. 앱은 `root`가 아닌 `user` 계정으로 실행하고, 영속 볼륨의 DB와 사진 경로에만 필요한 쓰기 권한을 준다.
- 상태와 버전: `/health`는 서비스 API 키 없이 `{"status":"ok"}`를 반환하고, `/version`은 배포 이미지에 고정해 넣은 `git_sha`와 `deployed_at`을 키 없이 반환한다. 배포 시각을 컨테이너 시작 때 새로 만들지 않아 VM 재시작 후에도 값이 유지되게 한다.
- VM에서의 사진 요청: VM에 Codex CLI가 없거나 사진 생성에 실패하면 사진 없이 안내 답변을 완료하고 대화 저장을 계속한다. 생성에 실패한 요청은 사진 사용량 예약도 되돌린다.
- 반영한 보완할 점과 반영하지 않은 보완할 점, 각각의 이유: 위 항목을 2단계 구현에 반영한다. 외부 요청은 nginx의 8001 포트만 공개하고 FastAPI 앱 포트는 Compose 내부에서만 연결한다. HTTPS 적용 여부는 인증서와 도메인 준비 상태를 확인해 배포 설계에서 별도로 정한다.

### 2단계 구현
- 직접 읽고 고친 것(`nginx.conf`, `compose.yaml` 포함): 없음
- PR 주소: https://github.com/whitesky2/idol_chatbot/actions/runs/52930564836/job/163872068489?pr=3

### 3단계 첫 배포
- 배포 주소: 34.47.123.113/
- 겪은 오류와 고친 방법: CI 중 오류가 발생하여 에이전트에게 원인 파악을 지시하고 답변을 읽은 뒤 제안한 방법대로 수정을 요청

### 4단계 자동 배포
- 정한 배포 조건, GitHub Actions 와 VM 에서 하는 일, 이유:
- 배포를 확인하는 방법과 실패했을 때 할 일:
- 반영한 보완할 점과 반영하지 않은 보완할 점, 각각의 이유:
- PR 주소:
- 배포한 commit 과 `/version` 의 값:
- 자동 배포 뒤에 대화가 남았는지:

### 5단계 Next.js 화면
- 로그인 토큰을 저장한 곳과 이유:
- 브라우저가 챗봇 서버에 직접 요청하지 않게 한 이유:
- 반영한 보완할 점과 반영하지 않은 보완할 점, 각각의 이유:
- 화면 주소:

### 심화에서 한 것
- 고른 심화:
- 최종 결정과 이유:
- 결과:

## 06. 제출 전 확인

마친 항목은 `[ ]` 안에 알파벳 `v`를 적어 `[v]`로 바꿉니다.

- [ ] 01절의 필수 확인 항목을 모두 확인했습니다
- [ ] 테스트가 통과하고, PR 에서는 이미지를 올리거나 배포하지 않았습니다
- [ ] main 에 병합하면 자동으로 배포되고, `/version` 의 `git_sha` 가 마지막 commit 과 같았습니다
- [ ] Vercel 의 화면에서 팬과 매니저로 로그인해 확인했고, 브라우저의 요청에 서비스 API 키가 없습니다
- [ ] `.env`, `.env.local`, `idol.db`, `photos/` 를 GitHub 저장소에 올리지 않았습니다
- [ ] 기술적 의사결정을 내 말로 적었습니다

플로우업 23차 과제에 아래 네 주소를 제출합니다. 채점할 때 두 배포 주소에 접속하므로, 제출한 뒤에도 VM 을 중지하지 않습니다.

- 챗봇 저장소: `https://github.com/사용자이름/idol-chatbot`
- 화면 저장소: `https://github.com/사용자이름/idol-front`
- 화면 주소: `https://idol-front-사용자이름.vercel.app`
- 챗봇 서버 주소: `http://고정외부IP:8001/docs`

마감은 12-31(목) 18:00 이고, 끝내지 못하면 01-04(월) 09:00 전까지 제출합니다.
