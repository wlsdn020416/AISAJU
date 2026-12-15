<div align="center">

# AISAJU

**Groq API로 만든 터미널 사주 상담 챗봇**

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![Groq](https://img.shields.io/badge/LLM-Groq%20gpt--oss--120b-F55036)
![Rich](https://img.shields.io/badge/TUI-rich-FAD000)
![Conda](https://img.shields.io/badge/env-conda-44A833?logo=anaconda&logoColor=white)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS-lightgrey)

<img src="docs/images/01_select.svg" width="100%" alt="분석가 선택 화면">

</div>

<br>

## 기능

- **계산은 코드, 해석은 LLM**: 사주 간지는 `lunar-python`으로 정확히 계산하고, LLM은 계산된 데이터만 근거로 해석합니다.
- **사주 몰라도 OK**: 전문용어 대신 쉬운 말과 비유로 풀어 주는 재미 위주의 상담입니다. 사주 화면 맨 위에 "한눈에 보는 나" 요약 카드가 나옵니다.
- **분석가 캐릭터 4명**: 고른 분석가의 말투와 성격으로 상담이 끝까지 진행됩니다.
- **터미널 그래픽**: AISAJU 타이틀, 오행 색으로 칠한 사주 원국, 오행 막대그래프를 보여 줍니다.
- **방향키 선택**: 분석가, 주제, 대화 메뉴를 방향키 + Enter로 고릅니다. 숫자 키로 바로 고를 수도 있습니다.
- **캐릭터 움직임**: 선택 중인 캐릭터가 눈을 깜빡이거나 팔·수염을 흔들고, 답변을 기다리는 동안에는 말하는 동작을 합니다.
- **반응형 화면**: 터미널 크기에 맞춰 카드 배치, 타이틀 크기, 표 형태가 바뀝니다.
- **끊기지 않는 상담**: 토큰 한도나 서버 장애가 생기면 다른 모델로 자동 전환합니다.
- **어디서든 종료**: 모든 화면에서 `q` / `종료` / `exit`로 나갈 수 있습니다.

| | 분석가 | 스타일 |
|:-:|---|---|
| 1 | **청운 할머니** | 40년 경력 동네 점집. 구수한 사투리 반말로 다독여 줌 |
| 2 | **명리학자 한 교수** | 근거부터 짚되 쉬운 비유로 풀어 주는 강의체 존댓말 |
| 3 | **도사 ZIN** | SNS 스타 MZ 점술가. 텐션 높은 친구 말투 |
| 4 | **산신령 백운도인** | 자연에 빗대어 말하는 근엄한 하오체 |

## 파일 구성

```
AISAJU/
├─ main.py                  # 실행 진입점 (전체 진행 흐름)
├─ saju/
│  ├─ calc.py               # 생년월일시 → 사주팔자·십신·오행·대운·세운 계산
│  ├─ knowledge.py          # 쉬운 말 사전, "한눈에 보는 나" 요약
│  ├─ personas.py           # 분석가 캐릭터 4명(말투·예시 대사·움직임) + 상담 주제 5개
│  ├─ llm.py                # 시스템 프롬프트 구성, Groq 호출, 모델 폴백
│  └─ ui/
│     ├─ common.py          # 콘솔, 입력(종료 처리), 방향키 선택, 반응형 격자
│     ├─ banner.py          # AISAJU 타이틀
│     ├─ anim.py            # 캐릭터 움직임 (프레임 애니메이션)
│     └─ screens.py         # 분석가 선택·출생 정보·사주 원국·주제·대화 메뉴 화면
├─ docs/
│  ├─ images/               # README 스크린샷
│  ├─ troubleshooting/      # 문제 해결 기록
│  └─ make_screenshots.py   # 스크린샷 생성 스크립트
├─ environment.yml          # conda 환경
├─ requirements.txt         # pip 패키지
└─ .env.sample              # API 키 예시
```

## 설치

Windows와 macOS(Intel, Apple Silicon) 모두 같은 방법으로 설치합니다.

```bash
conda env create -f environment.yml
conda activate saju
```

conda 없이 pip만 쓸 때는 Python 3.11 이상에서:

```bash
pip install -r requirements.txt
```

**추천 터미널**: Windows Terminal, VS Code 터미널, macOS 기본 터미널, iTerm2.
Windows의 옛날 `cmd` 창은 색과 선 문자가 깨질 수 있습니다.

## API 키 설정

1. [console.groq.com](https://console.groq.com/keys)에서 Groq API 키를 발급받습니다.
2. `.env.sample`을 `.env`로 복사합니다.

```bash
# Windows
copy .env.sample .env

# macOS / Linux
cp .env.sample .env
```

3. `.env` 파일에 키를 입력합니다. `.env`는 `.gitignore`에 들어 있어 커밋되지 않습니다.

```
GROQ_API_KEY=gsk_...
```

## 실행

```bash
python main.py
```

**진행 순서**: 분석가 선택 → 생년월일 입력 → 주제 선택 → 답변 → 대화 메뉴 → …

- 태어난 시각을 모르면 엔터만 누르면 시주를 빼고 봅니다.
- 음력 생일과 윤달도 입력할 수 있습니다.

**대화 메뉴** (답변이 끝날 때마다 나옴)

| 메뉴 | 동작 |
|---|---|
| 질문하기 | 질문을 직접 입력 (빈 칸으로 Enter면 메뉴로 돌아감) |
| 다른 주제 | 성격 · 연애 · 재물 · 직업 · 올해운 다시 고르기 |
| 사주 보기 | 사주 원국 다시 보기 |
| 종료 | 분석가의 작별 인사 후 종료 |

**조작 키**

| 키 / 입력 | 동작 |
|---|---|
| `←` `→` `↑` `↓` + `Enter` | 분석가 · 주제 · 대화 메뉴 카드 고르기 |
| 숫자 키 | 해당 번호 카드 바로 선택 |
| `메뉴` (입력창) | 주제 다시 고르기 |
| `사주` (입력창) | 사주 원국 다시 보기 |
| `q` / `종료` / `exit` / `Esc` | 종료 (대화 중이면 분석가가 작별 인사) |

## 동작 흐름도 (Flowchart)

```mermaid
flowchart TD
    A([python main.py]) --> B[분석가 선택<br>방향키 · 캐릭터 움직임]
    B --> C[생년월일 · 시각 · 양/음력 · 성별 입력]
    C --> D[saju/calc.py<br>만세력 계산]
    D --> E[한눈에 보는 나 + 사주 원국 화면]
    E --> F[주제 선택<br>성격 · 연애 · 재물 · 직업 · 올해운]
    F --> G[saju/llm.py<br>캐릭터 + 쉬운 말 규칙 + 사주 데이터]
    G --> H{Groq 호출}
    H -- 성공 --> I[캐릭터 말투로 답변]
    H -- 한도 초과·장애 --> J[다음 모델로 전환<br>120b → 20b → qwen]
    J --> H
    J -- 전부 실패 --> K[캐릭터 안내 후 메뉴로]
    I --> L[대화 메뉴]
    K --> L
    L -- 질문하기 --> G
    L -- 다른 주제 --> F
    L -- 사주 보기 --> E
    L -- 종료 --> M([작별 인사])
```

만세력 계산에서 반영하는 것:
- 양력/음력 변환 (한국천문연구원 기준)
- 서울 기준 진태양시 보정 (-30분)
- 1987~88년 서머타임
- 절기 기준 월주, 성별·음양에 따른 대운 순행/역행

## 실행 화면

### ① 출생 정보 입력

<img src="docs/images/02_birth.svg" width="100%" alt="출생 정보 입력">

### ② 한눈에 보는 나 + 사주 원국 + 주제 선택

<img src="docs/images/03_saju.svg" width="100%" alt="사주 원국">

### ③ 분석가 답변 → 대화 메뉴

<img src="docs/images/04_chat.svg" width="100%" alt="상담 답변">

## 사용 모델

**LLM (Groq)**: 위에서부터 차례로 쓰고, 한도 초과나 장애가 생기면 다음 모델로 넘어갑니다.

| 순서 | 모델 | 역할 | 설정 |
|---|---|---|---|
| 1 | `openai/gpt-oss-120b` | 기본. 해석 정확도가 가장 좋음 | `reasoning_effort="low"` |
| 2 | `openai/gpt-oss-20b` | 예비 1 | `reasoning_effort="low"` |
| 3 | `qwen/qwen3.8-27b` | 예비 2 (다른 계열) | `reasoning_format="hidden"` |

- 답변 최대 1,200 토큰, 최근 4턴의 대화만 전송
- 설정 위치: `saju/llm.py`의 `MODELS`, `MAX_TOKENS`, `HISTORY_TURNS`
- 작은 모델일수록 오행 관계를 가끔 거꾸로 말할 수 있어, 예비 모델로 넘어가면 해석 정확도가 조금 떨어질 수 있습니다.

**사주 계산 (LLM 아님)**

| 라이브러리 | 용도 |
|---|---|
| `lunar-python` | 사주팔자, 십신, 대운 계산 |
| `korean-lunar-calendar` | 음력 → 양력 변환 (한국천문연구원 기준) |

## 트러블슈팅

만들면서 겪은 문제와 해결 과정은 [docs/troubleshooting](docs/troubleshooting/README.md)에 정리했습니다.

| # | 문제 | 결과 |
|---|---|---|
| [01](docs/troubleshooting/01_jargon.md) | 전문용어가 너무 많아 사주를 모르면 읽기 어려움 | 전문용어 77개 → 9개 |
| [02](docs/troubleshooting/02_persona_tone.md) | 캐릭터 말투가 컨셉대로 나오지 않음 | 말투 유지율 14% → 78% |
| [03](docs/troubleshooting/03_llm_fallback.md) | AI 토큰 한도·장애가 생기면 프로그램이 꺼짐 | 모델 자동 전환, 토큰 39% 절약 |

<br>

> 사주 해석은 재미와 참고용입니다. 건강·투자·법률 같은 중요한 결정은 전문가와 상의하세요.
