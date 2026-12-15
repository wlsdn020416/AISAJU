<div align="center">

# AISAJU

**캐릭터 분석가와 대화하는 터미널 사주 상담 챗봇**

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![Groq](https://img.shields.io/badge/LLM-Groq%20gpt--oss--120b-F55036)
![Rich](https://img.shields.io/badge/TUI-rich-FAD000)
![Conda](https://img.shields.io/badge/env-conda-44A833?logo=anaconda&logoColor=white)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS-lightgrey)

<img src="docs/images/01_select.svg" width="100%" alt="분석가 선택 화면">

</div>

<br>

## 특징

- **계산은 코드, 해석은 LLM**: 사주 간지는 `lunar-python`으로 정확히 계산하고, LLM은 계산된 데이터만 근거로 해석합니다. LLM이 일주를 잘못 뽑는 문제를 원천 차단합니다.
- **분석가 캐릭터 4명**: 고른 분석가의 말투와 성격으로 상담이 끝까지 진행됩니다.
- **터미널 그래픽**: 사주 원국은 오행 색으로, 오행 분포는 막대그래프로 보여 줍니다.
- **방향키 선택**: 분석가, 주제, 대화 메뉴를 방향키로 고르고 Enter로 선택합니다. 숫자 키로 바로 고를 수도 있습니다.
- **캐릭터 움직임**: 선택 중인 캐릭터가 눈을 깜빡이거나 팔·수염을 흔들고, 답변을 기다리는 동안에는 말하는 동작을 합니다.
- **반응형 화면**: 터미널 폭에 맞춰 카드 배치, 타이틀 크기, 표 형태가 바뀝니다.
- **어디서든 종료**: 모든 화면에서 `q` / `종료` / `exit`로 나갈 수 있습니다.

## 분석가

| | 분석가 | 스타일 |
|:-:|---|---|
| 1 | **청운 할머니** | 40년 경력 동네 점집. 구수한 반말로 다독여 줌 |
| 2 | **명리학자 한 교수** | 근거(간지·십신·오행)부터 짚는 냉철한 존댓말 |
| 3 | **도사 ZIN** | SNS 스타 MZ 점술가. 텐션 높은 친구 말투 |
| 4 | **산신령 백운도인** | 자연에 빗대어 말하는 근엄한 하오체 |

## 화면

### ① 출생 정보 입력

<img src="docs/images/02_birth.svg" width="100%" alt="출생 정보 입력">

### ② 사주 원국 + 주제 선택

<img src="docs/images/03_saju.svg" width="100%" alt="사주 원국">

### ③ 분석가 답변 → 대화 메뉴

<img src="docs/images/04_chat.svg" width="100%" alt="상담 답변">

## 실행

Windows와 macOS(Intel, Apple Silicon) 모두 같은 방법으로 실행합니다.

**1. 환경 만들기**

```bash
conda env create -f environment.yml
conda activate saju
```

**2. API 키 설정**: `.env.sample`을 `.env`로 복사한 뒤 `GROQ_API_KEY`를 입력합니다.

```bash
# Windows
copy .env.sample .env

# macOS / Linux
cp .env.sample .env
```

**3. 실행**

```bash
python main.py
```

> conda 없이 pip만 쓸 때는 `pip install -r requirements.txt` (Python 3.11 이상)
> Groq API 키는 [console.groq.com](https://console.groq.com/keys)에서 발급받을 수 있습니다.

**추천 터미널**: Windows Terminal, VS Code 터미널, macOS 기본 터미널, iTerm2.
Windows의 옛날 `cmd` 창은 색과 선 문자가 깨질 수 있습니다.

## 사용법

```
분석가 선택 → 생년월일 입력 → 주제 선택 → 답변 → 대화 메뉴 → ...
```

답변이 끝날 때마다 대화 메뉴가 나옵니다.

| 메뉴 | 동작 |
|---|---|
| 질문하기 | 질문을 직접 입력 (빈 칸으로 Enter면 메뉴로 돌아감) |
| 다른 주제 | 성격 · 연애 · 재물 · 직업 · 올해운 다시 고르기 |
| 사주 보기 | 사주 원국 다시 보기 |
| 종료 | 분석가의 작별 인사 후 종료 |

**카드 선택 키** (분석가 · 주제 · 대화 메뉴)

| 키 | 동작 |
|---|---|
| `←` `→` `↑` `↓` | 카드 이동 |
| `Enter` | 선택 |
| 숫자 키 | 해당 번호 카드 바로 선택 |
| `q` / `Esc` | 종료 |

**입력창 명령어** (생년월일, 질문 입력 중)

| 입력 | 동작 |
|---|---|
| `메뉴` | 주제 다시 고르기 |
| `사주` | 사주 원국 다시 보기 |
| `q` / `종료` / `exit` | 종료 (대화 중이면 분석가가 작별 인사) |

- 태어난 시각을 모르면 엔터만 누르면 시주를 빼고 봅니다.
- 음력 생일과 윤달도 입력할 수 있습니다.

## 동작 원리

```mermaid
flowchart LR
    A[생년월일시 입력] --> B[saju/calc.py<br>만세력 계산]
    B --> C[사주 데이터 JSON<br>사주팔자·십신·오행<br>대운·세운]
    C --> D[saju/llm.py<br>시스템 프롬프트]
    P[분석가 캐릭터] --> D
    K[기초 사전] --> D
    D --> E[Groq LLM]
    E --> F[캐릭터 말투로 해석]
```

계산할 때 반영하는 것:
- 양력/음력 변환 (한국천문연구원 기준)
- 서울 기준 진태양시 보정 (-30분)
- 1987~88년 서머타임
- 절기 기준 월주, 성별·음양에 따른 대운 순행/역행

## 폴더 구조

```
chatbot/
├─ main.py              # 실행 진입점 (전체 진행 흐름)
├─ saju/
│  ├─ calc.py           # 생년월일시 → 사주팔자·십신·오행·대운·세운
│  ├─ knowledge.py      # 해석용 기초 사전 (천간·지지·십신)
│  ├─ personas.py       # 분석가 캐릭터 4명 + 상담 주제 5개
│  ├─ llm.py            # 시스템 프롬프트 구성, Groq 호출
│  └─ ui/
│     ├─ common.py      # 콘솔, 입력(종료 처리), 반응형 격자
│     ├─ banner.py      # AISAJU 타이틀
│     ├─ anim.py        # 캐릭터 움직임 (프레임 애니메이션)
│     └─ screens.py     # 분석가 선택·출생 정보·사주 원국·주제·대화 메뉴
├─ docs/
│  ├─ images/           # README 스크린샷
│  └─ make_screenshots.py
├─ environment.yml
├─ requirements.txt
└─ .env.sample
```

## 참고

- 사주 해석은 재미와 참고용입니다. 건강·투자·법률 같은 중요한 결정은 전문가와 상의하세요.
- 작은 모델일수록 오행 관계(상생·상극)를 가끔 거꾸로 말할 수 있어 `gpt-oss-120b`를 기본으로 씁니다. 모델은 `saju/llm.py`의 `MODEL`에서 바꿀 수 있습니다.
- 스크린샷 다시 만들기: `python docs/make_screenshots.py` (마지막 화면은 실제 API 호출)

<div align="center"><sub>2026.12 · Python · Groq · rich</sub></div>
