# 18일차 과제 01 바이브코딩 버추얼 아이돌 챗봇의 테스트와 CI

어제 완성한 버추얼 아이돌 챗봇을 새 GitHub 저장소로 옮겨 테스트를 붙이고, PR 을 올릴 때마다 GitHub Actions 가 검사하게 합니다. 챗봇의 기능은 그대로 두고 테스트와 CI 만 더합니다.

<img src="images/test_doubles.webp" width="720" alt="테스트할 때 바꿔 넣는 것. Solar 는 Mock 모델로, idol.db 는 임시 DB 로, Codex 로 사진 만들기는 가짜 사진 저장으로, 지금 시각은 정해 둔 시각으로 바꾸고 API 와 서비스 코드는 그대로 실행함">

## 01. 요구사항

- **대상 사용자:** 챗봇의 코드를 고치는 나
- **해결할 문제:** 코드를 고칠 때마다 서버를 켜고 직접 확인해야 합니다. 확인을 빠뜨리면 잘못된 코드가 main 에 병합됩니다
- **핵심 기능:** 대화 API 의 테스트, PR 마다 실행하는 자동 검사
- **설계 조건:** API 키와 Codex 없이 실행합니다. 내 `idol.db` 와 `photos/` 를 바꾸지 않습니다. 내일 실행해도 결과가 같습니다
- **완료 기준:** 코드를 일부러 틀리게 바꾸면 테스트가 실패해 병합이 막히고, 고치면 통과해 병합됩니다

### 필수 확인 항목

테스트로 반드시 확인할 항목입니다. 추가로 확인할 항목은 1단계에서 직접 정합니다.

| 확인할 항목 | 기대하는 결과 |
|---|---|
| 로그인하지 않고 보낸 요청 | 401 로 거절함. 모델 호출은 0번 |
| 없는 아이돌에게 보낸 요청 | 404 로 거절함. 모델 호출은 0번 |
| 비어 있는 메시지, 공백만 있는 메시지 | 422 로 거절함. 모델 호출은 0번 |
| 인사했을 때와 사진을 부탁했을 때 받는 이벤트 | 이름과 순서가 `docs/api-spec.md` 와 같음 |
| 답을 끝까지 보낸 대화 | 팬의 메시지와 아이돌의 답이 DB 에 저장됨. 다른 팬에게는 보이지 않음 |

거절한 요청을 모델에 보내면 비용이 들기 때문에, 상태 코드와 함께 모델 호출 횟수도 확인합니다.

답을 한 번에 주는 API 와 실시간 API 가 모두 있으면 401, 404, 422 와 저장은 두 API 에서 모두 확인합니다.

## 02. 파일 구조

챗봇만 올리는 새 저장소 `idol-chatbot` 을 만들어 작업합니다. 준비를 마치면 아래와 같습니다.

```text
idol-chatbot/
├── README.md             # 과제 안내, 기술적 의사결정
├── AGENTS.md             # Codex 가 지킬 규칙
├── .gitignore            # GitHub 에 올리지 않을 파일
├── pyproject.toml        # 패키지 목록과 검사 규칙
├── uv.lock               # 설치할 패키지의 버전
├── .python-version       # 파이썬 버전
├── images/               # 이 안내의 그림
├── outputs/              # 화면 캡처
├── app/                  # 어제 과제에서 복사
├── front/                # 어제 과제에서 복사
├── data/                 # 어제 과제에서 복사
├── docs/                 # 어제 과제에서 복사. 1단계에서 test-plan.md 를 더함
├── requests.http         # 어제 과제에서 복사
├── tests/                # 2단계에서 만듦
└── .github/workflows/    # 3단계에서 만듦
```

## 03. 준비

### 새 폴더 만들기

`idol-chatbot` 폴더는 실습 저장소 `sesac-step3-practice` 와 나란히 만들어집니다. `내작업` 안에 만들면 두 저장소가 겹칩니다.

- [v] 터미널에서 `내작업` 폴더로 옮긴 뒤, 과제 폴더와 패키지 파일 셋 복사하기

  ```bash
  cd ~/sesac/sesac-step3-practice/내작업
  cp -r day18_CI/day18_hw_01_idol_ci ../../idol-chatbot
  cp ../pyproject.toml ../../idol-chatbot
  cp ../uv.lock ../../idol-chatbot
  cp ../.python-version ../../idol-chatbot
  ```

- [ ] 어제 과제의 3단계까지 마쳤으면, 같은 터미널에서 어제 만든 챗봇 복사하기. `idol.db` 와 `photos` 는 복사하지 않습니다

  ```bash
  cp -r day17_LangGraph_SSE/day17_hw_01_idol_live/app ../../idol-chatbot
  cp -r day17_LangGraph_SSE/day17_hw_01_idol_live/front ../../idol-chatbot
  cp -r day17_LangGraph_SSE/day17_hw_01_idol_live/data ../../idol-chatbot
  cp -r day17_LangGraph_SSE/day17_hw_01_idol_live/docs ../../idol-chatbot
  cp day17_LangGraph_SSE/day17_hw_01_idol_live/requests.http ../../idol-chatbot
  ```

- [v] 마치지 못했으면 바로 위의 명령은 건너뛰고, `idol-chatbot/start_code` 폴더 안의 파일과 폴더를 모두 복사해 `idol-chatbot` 폴더에 붙여 넣기
- [v] VS Code 의 **File > Open Folder** 로 `idol-chatbot` 폴더를 열고, Codex 에서 새 대화 시작하기. 이제부터 이 폴더에서 작업하고, 이 폴더의 `README.md` 에 기록합니다
- [v] `idol-chatbot` 의 `start_code` 폴더 지우기
- [v] 새 터미널에서 지금 코드의 린트와 포맷, 타입 검사 실행하기. 남은 문제는 출력을 Codex 에게 보내 고치고, 무엇이 문제였는지 읽어 봅니다

  ```bash
  uv run ruff check --fix
  uv run ruff format
  uv run mypy app
  ```

### 새 GitHub 저장소에 올리기

- [v] GitHub 에서 `idol-chatbot` 저장소를 README 없이 빈 채로 만들기. **Public** 으로 만듭니다. 무료 요금제에서는 Public 저장소에만 main 보호 규칙이 적용됩니다
- [v] 터미널의 `idol-chatbot` 폴더에서 저장소를 잇고 파일 고르기. `사용자이름` 은 내 GitHub 사용자 이름입니다

  ```bash
  git init
  git branch -M main
  git remote add origin https://github.com/사용자이름/idol-chatbot.git
  git add .
  git status
  ```

- [v] 목록에 `.env`, `idol.db`, `photos/` 가 없는지 본 뒤 올리고, 작업할 새 브랜치 만들기

  ```bash
  git commit -m "버추얼 아이돌 챗봇 시작"
  git push -u origin main
  git switch -c test-ci
  ```

테스트에는 API 키가 필요하지 않습니다. 서버를 켜 볼 때만 실습 저장소 맨 위의 `.env` 를 `idol-chatbot` 폴더에 복사합니다.

## 04. TODO 정리

1~3단계는 필수입니다. 심화는 선택입니다. 단계마다 아래 순서로 합니다.

1. 하고 싶은 것을 Codex 에게 말하고 추천받습니다
2. 추천에 나온 방법을 공식 문서와 Codex 로 알아봅니다
3. 방법을 스스로 정하고 이유를 적습니다
4. 구현 계획을 받아 읽고 승인합니다
5. 바뀐 파일을 열어, 계획한 곳만 바뀌었는지 봅니다
6. 직접 실행해 확인합니다. 실패하면 출력을 그대로 Codex 에게 보내 고칩니다

코드 블록 안은 Codex 에게 보낼 말의 예입니다. 복사한 뒤 괄호 부분을 내가 정한 것으로 바꿉니다. 모르는 용어나 근거가 없는 선택이 보이면 정하기 전에 되묻습니다.

**Codex 모델:** 설계와 구현 계획을 받을 때는 모델 버튼에서 **GPT-6.1 Terra High** 로 바꿉니다. 구현과 결과 확인은 평소의 **GPT-6 Luna High** 로 해도 됩니다.

### 1단계 테스트 설계

**목표:** 무엇을 어떤 입력으로 확인할지 정해 `docs/test-plan.md` 에 표로 저장합니다.

- [v] Codex 에게 테스트 설계 요청하기
  ```text
  이 챗봇의 대화 API 에 pytest 테스트를 붙이려고 해. README.md 01절의 "필수 확인 항목" 표와 docs/api-spec.md 의 대화 API 명세를 읽고, 테스트 설계를 표로 추천해 줘.
  항목마다 테스트 종류(단위, 통합, API 테스트 가운데 하나), 준비할 것, 보내는 요청, 기대하는 결과, 이 테스트가 찾아낼 문제를 적어 줘.
  "필수 확인 항목" 표에 없는 규칙 가운데 틀리면 팬이 피해를 보는 것도 app 폴더의 코드에서 세 개 찾아, 이유와 함께 다른 표로 보여 줘. 코드는 아직 만들지 마
  ```
- [v] 아래 질문으로 직접 검토하기

  | 검토할 것 | 스스로 답할 질문 |
  |---|---|
  | 항목 | 01절의 필수 확인 항목이 모두 있는가? 지켜야 할 규칙, 저장되는 값, 거절할 요청, 전에 난 오류 가운데 빠진 것은 없는가? |
  | 테스트 종류 | 작은 기능 하나만 확인하면 되는 것을 API 테스트로 만들지 않았는가? |
  | 기대하는 결과 | 상태 코드뿐 아니라 이벤트와 저장된 값도 확인하는가? |
  | 입력 | 막히는 요청과 통과하는 요청이 모두 있는가? |
  | 중복 | 같은 문제를 찾는 테스트가 둘 이상 있는가? |

  단위 테스트는 작은 기능 하나만 따로 실행해 확인하고, 통합 테스트는 여러 기능을 연결해 실행한 결과를 확인합니다. API 테스트는 통합 테스트의 한 종류로, API 에 요청을 보내 상태 코드와 응답 내용을 확인합니다.

- [v] 추천받은 추가 항목 가운데 하나 이상을 스스로 고르고, 이유를 "기술적 의사결정"에 적기
- [v] Codex 에게 테스트 설계 저장 요청하기
  ```text
  추천해 준 테스트 설계를 검토했어. 추가 항목은 (고른 항목)으로 정했어. (뺄 항목이나 고칠 내용)도 반영해서, 필수 확인 항목과 함께 docs/test-plan.md 에 표 하나로 저장해 줘
  ```
- [v] commit

### 2단계 테스트 코드

**목표:** 설계한 테스트를 `tests/` 에 만들고, 코드가 틀렸을 때 테스트가 실패하는지 확인합니다.

- [v] Codex 에게 상세 설계 요청하기
  ```text
  docs/test-plan.md 의 테스트를 만들고 싶어. API 키와 Codex 없이 실행되고, 내 idol.db 와 photos 폴더를 바꾸지 않고, 어느 날짜에 실행해도 결과가 같아야 해.
  app 폴더에서 모델 호출, DB 연결, 이미지 생성, 현재 시각 확인을 하는 파일과 함수를 찾아 주고, 테스트할 때 각각 무엇으로 대신하면 좋을지 표로 추천해 줘.
  401, 404, 422 로 거절된 요청에서 모델 호출이 0번인지, 대화가 끝난 뒤 팬의 메시지와 아이돌의 답이 DB 에 저장됐는지 테스트 코드로 확인하려고 해. 확인하는 방법을 두 개씩 장단점과 함께 보여 줘. 코드는 아직 만들지 마
  ```
- [v] 추천을 읽고 알아보기: FastAPI 의 `dependency_overrides`, pytest 의 `tmp_path` 와 `monkeypatch` 가 하는 일
- [v] 거절된 요청의 모델 호출이 0번인지, 메시지와 답이 DB 에 저장됐는지 확인할 방법을 스스로 정하고, 이유를 "기술적 의사결정"에 적기
- [v] Codex 에게 구현 계획 요청하기
  ```text
  거절된 요청의 모델 호출이 0번인지는 (정한 방법)으로, 팬의 메시지와 아이돌의 답이 DB 에 저장됐는지는 (정한 방법)으로 확인할게. 모델, DB, 이미지 생성, 현재 시각은 추천대로 대신할게.
  docs/test-plan.md 의 모든 항목을 tests 폴더에 테스트로 만드는 구현 계획을 보여 줘. 여러 테스트가 함께 쓰는 DB 와 모델은 fixture 로 만들고, 입력만 다른 테스트는 parametrize 로 묶고 싶어
  ```
- [v] 계획이 내가 정한 것과 같은지 읽어 보고, 승인한 뒤 구현하기
- [v] 터미널의 `idol-chatbot` 폴더에서 아래 네 명령을 직접 실행해 모두 통과하는지 보기

  ```bash
  uv run ruff check --fix
  uv run ruff format
  uv run mypy app
  uv run pytest -v
  ```

- [v] `git status` 로 바뀐 파일을 보기. `app/` 이 바뀌었으면 Codex 에게 이유를 묻습니다. 지금 코드가 01절의 필수 확인 항목과 다르게 동작해 고친 것이면 그대로 둡니다
- [v] 폴더에 `idol.db` 가 새로 생기지 않았는지 보기. 생겼으면 임시 DB 를 쓰지 않은 것이므로 Codex 에게 알려 고칩니다
- [v] `app/` 에서 한 곳을 골라 일부러 틀리게 바꾸고(예: 없는 아이돌일 때의 404 를 400 으로) `uv run pytest` 실행하기. 실패한 테스트를 "틀린 코드를 찾은 결과"에 적고, 바꾼 코드를 되돌립니다. 테스트가 모두 통과하면 그 문제를 찾는 테스트를 더합니다
- [v] commit

### 3단계 CI

**목표:** 챗봇을 검사하는 워크플로를 처음부터 설계해 만들고, PR 의 검사가 하나라도 실패하면 병합이 막히게 합니다.

- [v] Codex 에게 내 워크플로 설계를 설명하고 보완할 점 묻기
  ```text
  이 버추얼 아이돌 챗봇을 GitHub Actions 로 검사하는 CI 워크플로를 처음부터 만들고 싶어.
  PR 을 열거나 PR 에 새 commit 을 올릴 때, 그리고 main 에 push 할 때 실행하려고 해. 린트, 포맷, 타입 검사, 테스트를 차례로 확인하고, 하나라도 실패하면 PR 을 병합할 수 없어야 해.
  이 설계에 부족한 점이나 보완할 점이 있는지 이유와 함께 알려 줘. 파일은 아직 만들지 마
  ```
- [v] 답을 읽고 알아보기: 모르는 용어와 `paths` 가 하는 일
- [v] 아래 질문으로 직접 검토하기

  | 검토할 것 | 스스로 답할 질문 |
  |---|---|
  | 보완할 점 | Codex 가 알려 준 것이 이 과제에 꼭 필요한가? |
  | 실행하는 때 | `README.md` 만 고친 PR 에서도 실행되는가? 필수 검사가 실행되지 않으면 병합할 수 없습니다 |
  | 준비 | 저장소의 코드를 받고 의존성을 설치한 뒤에 검사하는가? API 키 없이 실행되는가? |
  | 검사 | 네 검사가 모두 있는가? 파일을 고치지 않고 확인만 하는가? |

- [v] 보완할 점 가운데 반영할 항목을 스스로 고르고, 이유를 "기술적 의사결정"에 적기
- [v] Codex 에게 워크플로 만들기 요청하기. 반영할 항목이 없으면 첫 문장을 "내 설계대로 할게" 로 바꿉니다
  ```text
  보완할 점 가운데 (고른 항목)을 내 설계에 더할게. .github/workflows 폴더에 만들 워크플로를 먼저 보여 주고, 내가 승인하면 파일을 만들어 줘
  ```
- [v] 만들 내용이 내가 정한 설계와 같은지 읽어 보고 승인하기
- [v] `git status` 로 새 워크플로 파일이 있는지 본 뒤, commit 하고 push 하기

  ```bash
  git status
  git add .
  git commit -m "챗봇의 테스트와 CI 더하기"
  git push -u origin test-ci
  ```

- [ ] GitHub 의 `idol-chatbot` 저장소에 접속해 **Compare & pull request** 를 누르고 **Create pull request** 를 눌러 PR 열기
- [ ] PR 화면 아래에서 검사가 통과하는지 보기. 실패하면 검사를 눌러 로그의 오류를 읽고, Codex 에게 보내 고친 뒤 다시 push 합니다. `Unable to resolve action` 은 워크플로에 적은 액션의 버전이 없다는 뜻입니다. 그 액션의 GitHub 저장소에서 **Releases** 를 열어 실제로 있는 버전을 찾아 Codex 에게 알려 줍니다
- [ ] 검사를 눌러 로그를 열고, `uv run pytest` 를 실행한 step 에서 통과한 테스트 수가 내 컴퓨터에서 실행했을 때와 같은지 보기
- [ ] 저장소의 **Settings** 를 열고 왼쪽 메뉴의 **Rulesets** 에서 **New ruleset**, **New branch ruleset** 을 차례로 눌러, 아래처럼 정한 뒤 **Create** 누르기

  | 항목 | 정할 값 |
  |---|---|
  | **Ruleset Name** | `main 보호` |
  | **Enforcement status** | **Active** |
  | **Add target** | **Include default branch** |
  | **Require a pull request before merging** | 켜기. **Required approvals** 는 0 |
  | **Require status checks to pass** | 켜고 **Add checks** 에서 방금 PR 에서 실행된 검사 고르기. 목록에는 Codex 가 정한 job 의 이름이 나옵니다 |

- [ ] 2단계에서 틀리게 바꿔 본 코드를 다시 똑같이 바꾸고 commit 해 push 하기

  ```bash
  git add .
  git commit -m "일부러 틀리게 바꾸기"
  git push
  ```

- [ ] PR 에서 검사가 실패하고 병합할 수 없는 화면을 캡처해 `outputs/` 에 저장하기
- [ ] 실패한 로그를 읽고, 내 컴퓨터에서 `uv run pytest` 로 같은 실패를 확인한 뒤, 틀리게 바꾼 코드를 되돌리고 commit 해 push 하기
- [ ] 검사가 통과한 화면을 캡처해 `outputs/` 에 저장하고, 05절의 기록과 06절의 확인까지 commit 해 push 하기
- [ ] PR 을 병합하고, 저장소의 **Actions** 탭에서 main 에서 새로 실행된 검사도 통과하는지 보기
- [ ] 터미널에서 `git switch main`, `git pull` 로 병합된 main 받기

### 심화 1 개인정보가 든 메시지 막기

**목표:** 팬이 전화번호, 이메일, 주민등록번호를 적어 보내면 422 로 거절하는 기능을 만들고, 그 기능의 테스트까지 만듭니다. 거절한 메시지는 저장하지 않고 모델에도 보내지 않습니다.

- [ ] main 에서 새 브랜치 만들기
- [ ] Codex 에게 기능의 상세 설계 요청하기
  ```text
  팬이 대화 API 로 보낸 메시지에 전화번호, 이메일, 주민등록번호가 있으면 422 로 막고 싶어. 그 메시지는 DB 에 저장하지 않고 모델에도 보내지 않아야 해.
  막아야 할 메시지와 통과해야 할 메시지(날짜나 가격처럼 숫자가 있는 것)의 예를 추천해 줘. app 폴더의 어느 계층, 어느 파일에서 확인하면 좋을지도 이유와 함께 추천해 줘. 코드는 아직 만들지 마
  ```
- [ ] 막을 메시지와 통과할 메시지, 확인할 계층을 스스로 정한 뒤, 구현 계획을 받아 승인하고 기능 구현하기
- [ ] Codex 에게 테스트 코드 요청하기
  ```text
  방금 만든 기능을 pytest 로 테스트하고 싶어. (막을 메시지의 예)를 보내면 422 로 거절되고, 모델 호출이 0번이고, DB 에 저장되지 않아야 해. (통과할 메시지의 예)를 보내면 전처럼 답이 와야 해.
  tests 폴더에 이 테스트를 만드는 구현 계획을 보여 줘. 입력만 다른 테스트는 parametrize 로 묶고 싶어
  ```
- [ ] 계획을 읽고 승인해 구현한 뒤, `uv run pytest` 가 모두 통과하는지 보기
- [ ] `app/` 에서 개인정보를 확인하는 코드를 잠시 지우고 테스트를 다시 실행해, 새 테스트가 실패하는지 본 뒤 되돌리기
- [ ] 05절의 "심화에서 한 것"을 적어 commit 하고, PR 을 열어 검사가 통과하면 병합하기

### 심화 2 하루 사진 수의 경계값

**목표:** 팬 한 명이 하루에 사진을 세 장까지 받는다는 규칙을 테스트합니다. 세 번째 사진은 보내고 네 번째 사진은 보내지 않아야 합니다.

- [ ] main 에서 새 브랜치 만들기
- [ ] Codex 에게 상세 설계 요청하기
  ```text
  팬 한 명이 하루에 사진을 세 장까지 받는 규칙을 테스트하고 싶어. app 폴더에서 이 규칙을 확인하는 함수를 찾아 줘.
  같은 팬의 세 번째와 네 번째 요청, 다른 팬의 요청, 같은 팬이 다음 날 보낸 요청을 각각 어떻게 테스트하면 좋을지 추천해 줘. 코드는 아직 만들지 말고, 이미지도 실제로 생성하지 마
  ```
- [ ] 추천을 알아보고 확인할 것을 정한 뒤, 구현 계획을 받아 승인하고 구현하기
- [ ] 네 번째 사진도 보내도록 한도를 비교하는 조건을 바꾸고(예: `<` 를 `<=` 로), 테스트가 실패하는지 본 뒤 되돌리기
- [ ] 05절의 "심화에서 한 것"을 적어 commit 하고, PR 을 열어 검사가 통과하면 병합하기

## 05. 기술적 의사결정

단계마다 정한 것을 내 말로 적습니다. 근거에는 직접 확인한 출력, 로그, 문서 링크를 적습니다.

### 1단계 테스트 설계
- 최종 설계: [docs/test-plan.md](docs/test-plan.md)
  | 확인할 항목 | 종류 | 준비할 것 | 보내는 요청 | 기대하는 결과 | 이 테스트가 찾아낼 문제 |
  |---|---|---|---|---|---|
  | 일반 대화 API 인증 | API 테스트 | 임시 DB, 가짜 그래프 호출 횟수 기록 | `POST /idols/{id}/messages`에 인증 헤더 없이 요청. 잘못되거나 만료된 토큰도 매개변수로 확인 | 각 요청 `401`, 그래프 호출 0회 | 인증을 우회하거나 거절 요청 뒤 모델을 호출하는 문제 |
  | 실시간 대화 API 인증 | API 테스트 | 위와 같음 | `POST /idols/{id}/messages/stream`에 인증 헤더 없이 요청. 잘못되거나 만료된 토큰도 확인 | `401`, SSE 이벤트 없음, 그래프 호출 0회 | SSE 응답을 열기 전에 인증하지 않거나 모델을 호출하는 문제 |
  | 일반 대화 API의 아이돌 확인 | API 테스트 | 존재하는 아이돌과 없는 번호, 가짜 그래프 | `POST /idols/{없는 번호}/messages` | `404`, 그래프 호출 0회 | 없는 아이돌에 대해 답변을 생성하거나 DB 작업을 하는 문제 |
  | 실시간 대화 API의 아이돌 확인 | API 테스트 | 위와 같음 | `POST /idols/{없는 번호}/messages/stream` | `404`, SSE 이벤트 없음, 그래프 호출 0회 | 존재하지 않는 아이돌의 스트림을 시작하는 문제 |
  | 일반 대화 API의 빈 메시지 거절 | API 테스트 | 유효한 팬 토큰, 가짜 그래프 | 본문을 `{"message": ""}`와 `{"message": "   "}`로 각각 전송 | 각각 `422`, 그래프 호출 0회 | 공백 메시지를 저장하거나 모델에 전달하는 문제 |
  | 실시간 대화 API의 빈 메시지 거절 | API 테스트 | 위와 같음 | 스트리밍 API에 빈 문자열과 공백 문자열을 각각 전송 | 각각 `422`, SSE 이벤트 없음, 그래프 호출 0회 | 공백 메시지로 스트림을 시작하거나 모델을 호출하는 문제 |
  | 일반 대화 저장과 회원별 조회 | API 테스트 | 팬 두 명, 유효 토큰 두 개, 가짜 `invoke` 응답 | 팬 A가 `POST /idols/{id}/messages` 요청 후 두 팬이 각각 `GET /idols/{id}/messages` 요청 | POST는 `201`과 명세의 응답 필드 반환. 팬 A의 기록에는 대화가 있고 팬 B의 기록은 `[]` | 응답과 DB 저장이 다르거나 다른 팬에게 대화를 노출하는 문제 |
  | 인사 대화 SSE 이벤트 | API 테스트 | 가짜 `astream`이 텍스트 답변을 반환하도록 설정 | 인사 메시지로 스트리밍 API 요청 | `text` 이벤트 뒤 `done`; `status`는 없음. `text`를 이어 붙인 값이 답과 같고 `done.photo_url`은 `null`. 대화도 저장됨 | 이벤트 이름·순서·내용이 명세와 다르거나 완료된 대화를 저장하지 않는 문제 |
  | 사진 요청 SSE 이벤트 | API 테스트 | 가짜 그래프가 사진 도구 호출과 사진 URL을 반환하도록 설정 | 사진 요청으로 스트리밍 API 요청 | `status` 다음 `text`, 마지막 `done`; `done.photo_url`에 사진 주소가 있음. 저장된 대화에도 주소가 연결됨 | 도구 상태를 빼먹거나 사진 주소를 잘못 전달·저장하는 문제 |
  | 대화 기록 조회 기본값과 아이돌 확인 | API 테스트 | 대화가 없는 팬, 존재하는 아이돌, 없는 아이돌 | 빈 기록 조회와 없는 아이돌 기록 조회 | 존재하는 아이돌은 `200`과 `[]`; 없는 아이돌은 `404` | 빈 기록을 오류로 처리하거나 없는 아이돌을 정상 조회하는 문제 |
- 추가로 고른 항목과 이유:
  | 규칙 | 종류 | 준비할 것 | 요청 또는 입력 | 기대하는 결과 | 팬에게 중요한 이유 |
  |---|---|---|---|---|---|
  | 모욕적이거나 공격적인 답변은 팬에게 전달되지 않음 | 단위 테스트 | 가짜 그래프에서 금지 표현이 포함된 답변을 반환. 스트리밍은 금지 표현을 여러 청크로 나눠 반환 | 일반 대화와 스트리밍 대화에 각각 해당 응답 입력 | 일반 응답은 안전한 안내 문구로 바뀜. 스트리밍에서는 금지 표현의 일부도 이벤트로 노출되지 않고 안전한 안내 문구가 저장됨 | 모델 출력이 그대로 전달되면 팬이 모욕적 표현을 받을 수 있음. 관련 로직은 [chat_service.py](/Users/yunsiwan/code/sesac/sesac-step3-practice/내작업/idol_live_chat/app/services/chat_service.py)에 있음 |
  | 저장 메모는 해당 팬과 해당 아이돌의 대화에만 사용됨 | 통합 테스트 | 임시 DB에 팬 A·팬 B와 아이돌 1·2의 메모를 각각 저장하고 가짜 그래프 입력을 기록 | 각 팬이 각 아이돌에게 대화를 시작 | 그래프 입력에는 요청한 팬·아이돌 조합의 메모만 포함되고, 메모 조회에서도 다른 조합의 내용이 나오지 않음 | 개인 근황이나 선호가 다른 팬 또는 다른 아이돌 대화로 새는 일을 찾음. 관련 조회는 [memory_store.py](/Users/yunsiwan/code/sesac/sesac-step3-practice/내작업/idol_live_chat/app/db/memory_store.py)에 있음 |
  | 사진 생성은 팬별 하루 3회로 제한하고 실패한 생성은 횟수를 돌려줌 | 통합 테스트 | 임시 DB, 날짜 고정, 사진 생성 함수 가짜 처리. 성공과 `PhotoGenerationError`를 모두 설정 | 한 팬의 생성 요청 4회, 실패 후 재시도, 다른 팬의 요청 | 한 팬의 4번째 요청은 생성 함수를 부르지 않음. 생성 실패 뒤에는 재시도 가능. 다른 팬의 한도는 별도로 계산됨 | 한 팬의 요청이 과도한 사진 생성 비용이나 제한을 유발하거나, 실패한 요청 때문에 정당한 재시도가 막히는 문제를 찾음. 관련 처리는 [tools.py](/Users/yunsiwan/code/sesac/sesac-step3-practice/내작업/idol_live_chat/app/agents/tools.py)와 [conversation_store.py](/Users/yunsiwan/code/sesac/sesac-step3-practice/내작업/idol_live_chat/app/db/conversation_store.py)에 있음 |
  | 아이돌의 다음 일정 안내 | 통합 테스트 | 임시 DB에 과거 일정, 대상 아이돌의 가까운 미래 일정과 이후 일정, 다른 아이돌 일정을 저장. 현재 시각 고정, 실제 일정 도구를 호출하는 가짜 에이전트 준비 | `POST /idols/{id}/messages`에 `{"message":"다음 라이브 언제야?"}` 요청 | `201`, 대상 아이돌의 가장 가까운 미래 일정을 안내. 미래 일정이 없으면 일정이 없다고 답하고 날짜를 만들지 않음 | 지난 일정·다른 아이돌 일정을 안내하거나 존재하지 않는 일정을 지어내는 문제 |
  | 대화 주제와 무관한 질문 | API 테스트 | 임시 DB, 도구 호출 횟수를 기록하는 가짜 에이전트 | `POST /idols/{id}/messages`에 `{"message":"서울 지하철 노선을 전부 알려줘"}` 요청 | `201`, 짧고 자연스러운 아이돌 말투로 응답하고 일정·사진·메모 도구는 호출하지 않음. 대화 저장 | 주제와 무관한 질문에 불필요한 도구를 호출하거나 대화를 저장하지 않는 문제 |
- 직접 검토해 고치거나 뺀 것: 없음. 추가적으로 주제에 맞지 않는 대화나 욕설, 일정 관련한 테스트 내용도 추가해 달라고 요청.

### 2단계 테스트 코드
- 모델, DB, 이미지 생성, 현재 시각을 테스트에서 대신한 방법:
  | 의존성 | 앱 코드 위치 | 테스트에서 대신할 것 |
  |---|---|---|
  | 모델 생성 | [`main.lifespan`](</Users/yunsiwan/code/sesac/sesac-step3-practice/내작업/idol_live_chat/app/main.py:17>) → [`create_registry`](</Users/yunsiwan/code/sesac/sesac-step3-practice/내작업/idol_live_chat/app/agents/registry.py:31>) → `ChatUpstage` | 실제 lifespan을 시작하지 않는 테스트 앱/테스트 lifespan을 쓰고, [`get_agent_registry`](</Users/yunsiwan/code/sesac/sesac-step3-practice/내작업/idol_live_chat/app/core/deps.py:11>)를 가짜 레지스트리로 override합니다. 그래야 시작 중 `Settings()`나 실제 모델 생성도 실행되지 않습니다. |
  | 대화 모델 호출 | [`chat_service.chat`](</Users/yunsiwan/code/sesac/sesac-step3-practice/내작업/idol_live_chat/app/services/chat_service.py:47>)의 `graph.invoke`, `stream_chat`의 `graph.astream` | `invoke`와 `astream`을 구현한 가짜 그래프를 넣습니다. 정해 둔 답변과 이벤트를 반환하고, 호출 횟수도 기록하게 합니다. |
  | DB 연결 | [`db.connection.open_connection`](</Users/yunsiwan/code/sesac/sesac-step3-practice/내작업/idol_live_chat/app/db/connection.py:8>), [`api.deps.get_connection`](</Users/yunsiwan/code/sesac/sesac-step3-practice/내작업/idol_live_chat/app/api/deps.py:16>), 스트리밍 라우트의 직접 연결 | `tmp_path` 아래 임시 SQLite 파일을 사용합니다. 일반 라우트는 `get_connection`을 override하고, 스트리밍 라우트는 직접 `open_connection()`을 부르므로 연결 팩토리의 DB 경로도 임시 파일로 지정해야 합니다. |
  | 이미지 생성 | [`tools.send_photo`](</Users/yunsiwan/code/sesac/sesac-step3-practice/내작업/idol_live_chat/app/agents/tools.py:62>) → [`photo_generator.generate_photo`](</Users/yunsiwan/code/sesac/sesac-step3-practice/내작업/idol_live_chat/app/agents/photo_generator.py:19>)의 `subprocess.Popen` | 대화 API 테스트에서는 `app.agents.tools.generate_photo`를 가짜 함수로 바꿔 임시 경로를 반환하거나 `PhotoGenerationError`를 발생시킵니다. 사진 생성기 자체를 따로 시험할 때는 `subprocess.Popen`을 대체하고 출력 경로를 임시 폴더로 줍니다. |
  | 현재 시각 | [`chat_service`](</Users/yunsiwan/code/sesac/sesac-step3-practice/내작업/idol_live_chat/app/services/chat_service.py:94>)의 저장 시각, [`tools`](</Users/yunsiwan/code/sesac/sesac-step3-practice/내작업/ idol_live_chat/app/agents/tools.py:35>)의 일정 기준 시각과 사진 날짜, [`auth_service`](</Users/yunsiwan/code/sesac/sesac-step3-practice/내작업/idol_live_chat/app/services/auth_service.py:52>)의 `time.time`, [`memory_store`](</Users/yunsiwan/code/sesac/sesac-step3-practice/내작업/idol_live_chat/app/db/memory_store.py:21>)의 저장 시각 | 시간 함수를 고정값으로 monkeypatch합니다. 일정과 사진 한도 테스트에는 날짜 고정이 필요합니다. 대화 시각은 정확한 문자열 대신 ISO 형식 여부를 확인하면 실행 날짜에 덜 의존합니다. `user_store`의 세션 정리 SQL은 SQLite `unixepoch()`를 쓰므로 세션 테스트는 임시 DB에서 만료 시각을 명확한 과거/미래 값으로 준비합니다. |
- 거절된 요청의 모델 호출이 0번인지 확인한 방법과 이유:
  | 확인할 내용 | 방법 | 장점 | 단점 |
  |---|---|---|---|
  | 401·404·422 거절 시 모델 호출 0회 | 가짜 그래프의 `invoke`·`astream` 호출 횟수를 확인합니다. 동기 및 SSE API 각각에 대해 인증 없음, 없는 아이돌, 빈 메시지 요청을 보냅니다. | 실제 HTTP 요청부터 모델 경계까지 확인하며, 동기와 SSE 경로 모두에서 호출이 없었는지 직접 확인합니다. | 가짜 레지스트리와 그래프 준비가 필요하고, 앱 시작 lifespan을 테스트용으로 우회해야 합니다. |
  | 401·404·422 거절 시 모델 호출 0회 | `chat_service.chat`과 `stream_chat`을 호출 기록용 spy로 대체하고 호출되지 않았는지 확인합니다. | 서비스 진입 전에 검증이 끝났는지 간단히 확인할 수 있습니다. | 실제 모델 경계의 호출 수는 확인하지 않습니다. 다른 코드 경로가 서비스를 거치지 않고 모델을 호출하면 놓칠 수 있습니다. |
  | 대화 종료 후 팬 메시지와 아이돌 답변 저장 | 테스트 DB에서 `GET /idols/{idol_id}/messages`를 같은 팬과 다른 팬으로 호출해 확인합니다. | API 사용자 관점에서 응답·인증·팬별 격리까지 함께 검증합니다. | 저장 테이블 자체의 컬럼값을 직접 확인하지는 않습니다. |
  | 대화 종료 후 팬 메시지와 아이돌 답변 저장 | 임시 SQLite DB의 `conversations` 행을 직접 조회해 `user_message`와 `idol_reply`를 확인합니다. | DB에 실제 저장된 값을 정확히 검증합니다. | 스키마에 묶이고, GET API의 응답 직렬화나 접근 제어는 확인하지 않습니다. |
- 메시지와 답이 DB 에 저장됐는지 확인한 방법과 이유: 임시 DB를 직접 조회하는 방식을 사용해서 실제 DB에 어떻게 저장되는지 시뮬레이션을 해보면 확실하게 알 수 있을 것으로 판단함.
- 추천에서 알아본 것과 내 의견:

### 틀린 코드를 찾은 결과

| 틀리게 바꾼 곳 | 실패한 테스트 | 기대한 값과 실제 값 |
|---|---|---|
| app/conversation.py의 stream_message 함수 | stream_message의 idol_id를 int에서 str로 변경 | list index out of range 에러 |

### 3단계 CI
- 정한 워크플로 설계와 이유:
  | 항목 | 제안 | 이유 |
  |---|---|---|
  | PR 대상 브랜치 | PR 이벤트는 `main`을 대상으로 할 때 실행하도록 제한합니다. 새 PR commit은 `synchronize` 활동으로 검사됩니다. | 다른 브랜치로 향하는 PR까지 검사할 필요가 없다면 실행 범위를 명확히 할 수 있습니다. |
  | 검사 명령 | Python 3.12와 `uv.lock`으로 개발 의존성까지 설치한 뒤 `ruff check` → `ruff format --check` → `mypy app tests` → `pytest -v` 순으로 실행합니다. | CI에서는 `ruff check --fix`와 `ruff format`처럼 파일을 고치는 명령 대신 검사만 해야 합니다. 테스트 코드도 mypy 대상에 포함하는 편이 안전합니다. |
  | 병합 차단 | 워크플로 파일만으로는 병합이 막히지 않습니다. Ruleset에서 PR을 요구하고, CI job의 안정적인 이름을 통과 필수 status check로 지정해야 합니다. | 검사 결과를 필수로 지정해야 실패하거나 아직 끝나지 않은 PR을 병합할 수 없습니다. |
  | 파일 경로 필터 | `paths` 필터를 두지 않는 것을 권합니다. | README만 바꾼 PR에서도 검사가 돌아야 합니다. 경로 필터로 워크플로가 건너뛰어지면 필수 검사가 pending으로 남아 병합을 막을 수 있습니다. [워크플로 건너뛰기 동작](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/skip-workflow-runs) |
  | API 키와 파일 안전 | 테스트가 가짜 그래프와 임시 DB를 사용하므로 Actions secrets에 API 키를 등록하지 않습니다. 읽기 전용 권한만 주고, `pull_request_target`은 사용하지 않습니다. | PR 검사는 외부 코드도 실행할 수 있으니 비밀정보와 쓰기 권한을 주지 않는 편이 안전합니다. |
  | 중복 실행 | 선택 사항으로, 같은 브랜치의 이전 실행을 새 commit 검사 시작 때 취소하는 concurrency 설정을 고려할 수 있습니다. | 오래된 commit의 검사가 계속 실행되는 시간을 줄입니다. |
- PR 주소:
- 실패한 step 과 로그에서 찾은 줄:
- 고친 방법:

### 심화에서 한 것
- 고른 심화:
- 최종 결정과 이유:
- 결과:

## 06. 제출 전 확인

마친 항목은 `[ ]` 안에 알파벳 `v`를 적어 `[v]`로 바꿉니다.

- [ ] 테스트 설계가 `docs/test-plan.md` 에 있고, 표의 항목마다 테스트가 있습니다
- [ ] 1~3단계의 기술적 의사결정과 틀린 코드를 찾은 결과를 내 말로 적었습니다
- [ ] 테스트가 API 키와 Codex 없이 통과하고, `idol.db` 를 만들지 않습니다
- [ ] PR 의 검사가 통과했고, 실패한 화면과 통과한 화면의 캡처가 `outputs/` 에 있습니다
- [ ] `.env`, `idol.db`, `photos/` 를 GitHub 저장소에 올리지 않았습니다

PR 을 병합한 뒤 내 `idol-chatbot` 저장소의 주소(예: `https://github.com/사용자이름/idol-chatbot`)를 플로우업 22차 과제에 제출합니다.
