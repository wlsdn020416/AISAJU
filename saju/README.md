# saju 패키지

AISAJU의 핵심 코드입니다. 사주 계산, 쉬운 말 풀이, 캐릭터, LLM 호출, 터미널 화면을 맡습니다.
실행 진입점은 상위 폴더의 `main.py`입니다.

```
saju/
├─ calc.py        # 사주 계산
├─ knowledge.py   # 쉬운 말 사전, "한눈에 보는 나"
├─ personas.py    # 분석가 캐릭터, 상담 주제
├─ llm.py         # 프롬프트, Groq 호출, 모델 폴백
└─ ui/            # 터미널 화면
   ├─ common.py
   ├─ banner.py
   ├─ anim.py
   └─ screens.py
```

## calc.py

생년월일시로 사주를 계산합니다. LLM은 계산하지 않고, 여기서 나온 결과만 해석합니다.

| 이름 | 용도 |
|---|---|
| `calc_saju()` | 사주팔자, 십신, 지장간, 오행 개수, 대운, 올해 세운을 담은 dict 반환 |
| `lunar_to_solar()` | 음력(윤달 포함) → 양력 변환 (한국천문연구원 기준) |
| `wx_relation()` | 일간 기준 오행 관계 (나를 돕는 기운, 내가 다스리는 기운 등) |
| `ganzhi_kr()` | 한자 간지 → 한글 표기 (`甲子` → `갑자`) |
| `GAN`, `ZHI`, `SHISHEN` | 천간·지지·십신 한글 변환표 |
| `DST` | 1987~88년 서머타임 기간 |

계산 보정: 서울 기준 진태양시(-30분), 서머타임, 절기 기준 월주, 성별·음양에 따른 대운 방향

## knowledge.py

전문용어를 쉬운 말로 바꾸는 사전입니다.

| 이름 | 용도 |
|---|---|
| `EASY_WX` | 오행 → 자연 비유 (목 → 나무: 아이디어·성장) |
| `EASY_GAN` | 일간 10개 → 한마디 비유 (신 → 반짝이는 보석 같은 사람) |
| `EASY_SHISHEN` | 십신 10개 → 쉬운 뜻 (정재 → 꼬박꼬박 들어오는 돈) |
| `LUCKY` | 오행별 행운 색·아이템 |
| `KNOWLEDGE` | LLM에 넘기는 쉬운 말 사전 |
| `easy_summary()` | "한눈에 보는 나" 요약 (나는 / 많은 기운 / 부족한 기운 / 올해 키워드 / 행운 아이템) |

## personas.py

| 이름 | 용도 |
|---|---|
| `PERSONAS` | 분석가 4명. 이름, 색, temperature, 아스키 아트, 움직임 프레임, 성격 프롬프트, 말투 규칙(`style`), 예시 대사(`examples`), 인사·모델 전환·실패 안내 문구 |
| `TOPICS` | 상담 주제 5개 (성격, 연애, 재물, 직업, 올해운)와 주제별 질문 |

## llm.py

| 이름 | 용도 |
|---|---|
| `build_system()` | 시스템 프롬프트 구성: 캐릭터 → 쉬운 말 규칙 → 사주 데이터 → 사전 → 말투 재확인 |
| `style_hint()` | 질문 끝에 붙이는 말투 힌트 |
| `clean()` | 답변에 남은 제목·목록·굵은 글씨 정리 |
| `complete()` | 모델 폴백 호출 (120b → 20b → qwen). 한도 초과 모델은 `retry-after` 동안 건너뜀 |
| `generate()` | 답변 생성. `TWO_STEP`이면 분석 → 말투 입히기 두 번 호출 |
| `ask_llm()` | 생성 + 대기 애니메이션 + 화면 출력 + 대화 기록 저장 |
| `trim()` | 최근 `HISTORY_TURNS`턴만 남기기 |
| `LLMUnavailable` | 모든 모델이 실패했을 때의 예외 |

설정값: `MODELS`, `TWO_STEP`(기본 `False`), `MAX_TOKENS`(1200), `HISTORY_TURNS`(4), `DEFAULT_WAIT`(60초)

## ui/

| 파일 | 이름 | 용도 |
|---|---|---|
| `common.py` | `console`, `ask()`, `QuitApp` | 콘솔, 입력창, 어디서든 종료(`q`/`종료`/`exit`) |
| | `pick()` | 방향키·숫자 키·Enter로 카드 고르기 (`readchar` + `Live`) |
| | `interactive()` | 실제 터미널인지 확인 (아니면 번호 입력 방식) |
| | `fit()`, `grid_of()` | 터미널 폭에 맞춘 카드 크기·격자 배치 |
| | `quit_hint()` | 우측 하단 종료 안내 |
| `banner.py` | `show_title()` | AISAJU 타이틀 (폭에 따라 큰 글자 / 작은 글자 / 텍스트) |
| `anim.py` | `Character` | 시간에 맞춰 프레임을 바꾸는 캐릭터 움직임 |
| | `thinking()` | 답변 대기 중 말하는 캐릭터 표시 |
| `screens.py` | `choose_persona()` | 분석가 선택 (2x2 카드) |
| | `ask_birth()` | 생년월일·시각·양/음력·성별 입력 |
| | `show_saju()`, `easy_card()` | "한눈에 보는 나" 카드 + 사주 원국 표 + 오행 막대그래프 |
| | `choose_topic()` | 상담 주제 선택 |
| | `choose_action()` | 답변 후 대화 메뉴 (질문하기 / 다른 주제 / 사주 보기 / 종료) |

## 흐름

```
main.py
 → ui.banner.show_title
 → ui.screens.choose_persona        (personas.PERSONAS)
 → ui.screens.ask_birth
 → calc.calc_saju                   (사주 계산)
 → ui.screens.show_saju             (knowledge.easy_summary)
 → ui.screens.choose_topic          (personas.TOPICS)
 → llm.build_system → llm.ask_llm   (Groq 호출, 폴백)
 → ui.screens.choose_action         (반복)
```
