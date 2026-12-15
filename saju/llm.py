"""LLM 상담: 시스템 프롬프트 구성 + Groq 호출 (모델 폴백 + 토큰 절약)

TWO_STEP = True 이면 두 번 호출한다 (기본은 꺼짐, README 참고).
  1단계(분석): 사주 데이터로 말투 없는 쉬운 해설을 만든다. 낮은 temperature로 정확성 우선
  2단계(말투): 그 해설을 캐릭터 말투로 다시 쓴다. 데이터 없이 짧게 → 캐릭터 설정이 묻히지 않음
"""
import json
import os
import re
import time
from pathlib import Path

import groq
from dotenv import load_dotenv
from rich.markdown import Markdown
from rich.panel import Panel

from .knowledge import KNOWLEDGE, easy_summary
from .ui import console, thinking

load_dotenv(Path(__file__).resolve().parents[1] / ".env")   # 프로젝트 루트의 .env
# SDK 자체 재시도는 1번만: 길게 붙잡지 말고 빨리 다음 모델로 넘어가기
client = groq.Groq(api_key=os.getenv("GROQ_API_KEY"), max_retries=1, timeout=40)

# 위에서부터 차례로 시도. Groq 무료 한도는 모델마다 따로 계산됨
MODELS = [
    {"id": "openai/gpt-oss-120b", "label": "gpt-oss-120b", "extra": {"reasoning_effort": "low"}},
    {"id": "openai/gpt-oss-20b", "label": "gpt-oss-20b", "extra": {"reasoning_effort": "low"}},
    {"id": "qwen/qwen3.8-27b", "label": "qwen3.8-27b", "extra": {"reasoning_format": "hidden"}},
]
# 2단계(말투 입히기)는 쉬운 일이라 작은 모델부터: 큰 모델 한도는 1단계에 아껴 씀
REWRITE_MODELS = [MODELS[1], MODELS[0], MODELS[2]]

TWO_STEP = False         # True면 두 번 호출 (측정 결과 한 번 호출이 말투·속도·토큰 모두 나아서 기본은 끔)
ANALYSIS_TEMPERATURE = 0.3
MAX_TOKENS = 1200        # 답변(+추론) 최대 길이
HISTORY_TURNS = 4        # 시스템 프롬프트 외에 최근 몇 번의 문답만 보낼지
DEFAULT_WAIT = 60        # retry-after 헤더가 없을 때 쉬는 시간(초)

blocked_until = {}       # 한도 걸린 모델 → 다시 써도 되는 시각
usage_log = []           # (모델, 입력 토큰, 출력 토큰) 기록: 측정용
_prompts = {}            # build_system이 만들어 두는 2단계용 프롬프트
last_model = None        # 직전에 답한 모델 (바뀌면 안내)


class LLMUnavailable(Exception):
    """모든 모델이 실패: 화면에 안내만 하고 대화는 계속"""


def build_system(persona, saju):
    """대화 기록의 시스템 메시지(한 번 호출용). 두 번 호출용 프롬프트도 같이 준비해 둠"""
    _prompts["analysis"] = build_analysis_system(saju)
    _prompts["rewrite"] = build_rewrite_system(persona)
    data = json.dumps(saju, ensure_ascii=False, separators=(",", ":"))   # 들여쓰기 없이 → 토큰 절약
    # 데이터의 항목 이름을 모델이 그대로 따라 쓰므로, 보내기 전에 쉬운 이름으로 바꿈
    data = data.replace("세운", "올해흐름").replace("대운", "10년흐름")
    easy = json.dumps(easy_summary(saju), ensure_ascii=False, separators=(",", ":"))
    examples = "\n".join(f"- {e}" for e in persona["examples"])
    return (
        # 1) 캐릭터: 말투 규칙 + 예시 대사 (예시가 말투를 잡는 데 가장 효과가 큼)
        f"[너는 누구인가]\n{persona['prompt']}\n"
        f"[말투] {persona['style']}\n"
        f"[말투 예시] 내용은 따라 하지 말고 말투만 참고한다.\n{examples}\n\n"
        # 2) 듣는 사람과 답변 흐름 (제목 없이 대화하듯)
        "[듣는 사람] 사주를 전혀 모르는 손님이다. 재미로 보는 운세처럼 가볍고 쉽게 말한다.\n\n"
        "[답변 흐름] 마주 앉아 이야기하듯 말한다. 제목, 말머리(한 줄 요약, 쉬운 설명 등), 글머리 기호(-), "
        "굵은 글씨는 쓰지 않는다.\n"
        "- 주제 풀이: 첫 문장에 핵심을 말하고, 생활 속 예시로 3~4문장 풀어 준 뒤, "
        "마지막에 오늘 해볼 만한 작은 팁 하나를 캐릭터답게 건넨다. 전체 6~8문장.\n"
        "- 이어지는 질문: 하나의 상담이 계속되는 중이다. 인사나 호칭으로 다시 시작하지 말고, "
        "앞에서 한 풀이를 처음부터 되풀이하지 않는다. 앞 대화를 받아서(아까 말한 ~처럼) 질문에 바로 답한다. "
        "3~5문장, 팁은 어울릴 때만.\n\n"
        "[쉽게 말하기]\n"
        "- 전문용어는 한 답변에 2개까지만, 쓰면 바로 괄호로 쉬운 뜻을 붙인다. 예: 정재(꼬박꼬박 버는 돈)\n"
        "- 대운은 요즘 10년 흐름, 세운은 올해 흐름이라고 부른다. 대운·세운이라는 말은 쓰지 않는다.\n"
        "- 한자는 쓰지 않는다. 오행은 나무·불·흙·쇠·물처럼 자연에 빗대어 말한다.\n"
        "- 겁주거나 단정하지 말고, 조심할 점은 해결 팁과 함께 말한다.\n\n"
        "[정확성]\n"
        "- 사주는 새로 계산하지 말고 아래 데이터만 근거로 한다. [쉬운 요약]을 가장 먼저 활용한다.\n"
        "- 기운끼리 돕는지 누르는지는 반드시 '일간기준 오행관계'를 보고 말한다.\n"
        "- 따옴표로 단어를 감싸는 표현을 남발하지 않는다.\n"
        "- 건강·투자·법률처럼 중요한 결정은 전문가 상담을 권한다.\n\n"
        f"[쉬운 요약]\n{easy}\n\n[사주 데이터]\n{data}\n\n[쉬운 말 사전]\n{KNOWLEDGE}\n\n"
        # 3) 데이터가 길어 앞의 캐릭터 설정이 묻히지 않게 끝에서 한 번 더
        f"[마지막 확인] 지금부터 모든 문장을 {persona['name']}의 말투로 말한다. {persona['style']}"
    )


EASY_RULES = (
    "[쉽게 말하기]\n"
    "- 듣는 사람은 사주를 전혀 모르는 손님이다. 재미로 보는 운세처럼 가볍고 쉽게 말한다.\n"
    "- 전문용어는 한 답변에 2개까지만, 쓰면 바로 괄호로 쉬운 뜻을 붙인다. 예: 정재(꼬박꼬박 버는 돈)\n"
    "- 대운은 요즘 10년 흐름, 세운은 올해 흐름이라고 부른다. 대운·세운이라는 말은 쓰지 않는다.\n"
    "- 한자는 쓰지 않는다. 오행은 나무·불·흙·쇠·물처럼 자연에 빗대어 말한다.\n"
    "- 겁주거나 단정하지 말고, 조심할 점은 해결 팁과 함께 말한다.\n"
)


def build_analysis_system(saju):
    """1단계: 말투 없이 정확하고 쉬운 해설"""
    data = json.dumps(saju, ensure_ascii=False, separators=(",", ":"))
    data = data.replace("세운", "올해흐름").replace("대운", "10년흐름")
    easy = json.dumps(easy_summary(saju), ensure_ascii=False, separators=(",", ":"))
    return (
        "너는 사주 데이터를 쉬운 말로 풀어 주는 해설가다. 말투는 꾸미지 말고 평범한 반말 서술로 쓴다.\n\n"
        + EASY_RULES +
        "\n[해설 흐름] 제목·목록·굵은 글씨 없이 6~8문장. 첫 문장에 핵심, 생활 속 예시(연애·회사·친구·돈 습관)로 "
        "3~4문장 설명, 마지막에 오늘 해볼 만한 작은 팁 하나.\n\n"
        "[정확성]\n"
        "- 사주는 새로 계산하지 말고 아래 데이터만 근거로 한다. [쉬운 요약]을 가장 먼저 활용한다.\n"
        "- 기운끼리 돕는지 누르는지는 반드시 '일간기준 오행관계'를 보고 말한다.\n"
        "- 건강·투자·법률처럼 중요한 결정은 전문가 상담을 권한다.\n\n"
        f"[쉬운 요약]\n{easy}\n\n[사주 데이터]\n{data}\n\n[쉬운 말 사전]\n{KNOWLEDGE}"
    )


def build_rewrite_system(persona):
    """2단계: 해설을 캐릭터 말투로만 바꿔 쓰기"""
    examples = "\n".join(f"- {e}" for e in persona["examples"])
    return (
        f"[너는 누구인가]\n{persona['prompt']}\n"
        f"[말투] {persona['style']}\n"
        f"[말투 예시] 내용은 따라 하지 말고 말투만 참고한다.\n{examples}\n\n"
        "[할 일] 손님 질문과 [해설]이 주어진다. 해설을 네가 손님과 마주 앉아 말하듯 네 말투로 다시 말한다.\n"
        "- 해설의 내용, 숫자, 기운 이름은 바꾸거나 빼거나 새로 지어내지 않는다. 말투와 표현만 바꾼다.\n"
        "- 제목, 목록, 굵은 글씨, 한자 없이 6~8문장. 마지막 팁도 캐릭터답게 건넨다.\n"
        f"- 처음부터 끝까지 모든 문장을 {persona['name']}의 말투로 말한다."
    )


def style_hint(persona, followup=False, free=False):
    """질문 끝에 붙여 보내는 말투 힌트 (모델은 가장 최근 메시지를 가장 강하게 따름)

    followup: 앞에 대화가 있음 → 인사부터 다시 시작하지 않게
    free: 손님이 직접 한 질문 → 짧게 대화하듯
    """
    if not followup:   # 첫 풀이: 여는 말 예시로 말투를 잡음
        return (f"\n\n({persona['name']} 말투 그대로, 제목·목록·굵은 글씨 없이 마주 앉아 이야기하듯 답해 줘. "
                f"예: {persona['examples'][0]})")
    how = ("이 질문에 바로 3~5문장으로 답해 줘" if free
           else "새 주제로 넘어가지만 인사 없이 바로 풀이해 줘")
    # 이어지는 대화에서는 여는 말(examples[0]) 대신 중간 대사를 예시로 → 처음부터 다시 시작하는 느낌 방지
    return (f"\n\n(앞 대화에 이어서, 인사·호칭으로 다시 시작하거나 앞에서 한 말을 되풀이하지 말고 {how}. "
            f"{persona['name']} 말투 그대로, 제목·목록 없이. 예: {persona['examples'][1]})")


def clean(answer):
    """그래도 남은 보고서 형식(제목, 굵은 글씨, 목록 기호)을 대화체로 정리"""
    lines = []
    for line in answer.splitlines():
        t = line.strip()
        if re.fullmatch(r"(#+\s*)?\*\*[^*]{1,30}\*\*:?", t) or re.fullmatch(r"#+\s.*", t):
            continue                                   # '**타고난 성격**' 같은 제목 줄은 삭제
        t = re.sub(r"^[-*•·]\s+|^\d+[.)]\s+", "", t)   # 목록 기호 제거
        t = re.sub(r"\*\*(.+?)\*\*", r"\1", t)          # 굵은 글씨 제거
        lines.append(t)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def trim(messages, turns=HISTORY_TURNS):
    """시스템 프롬프트 + 최근 turns번의 문답(+이번 질문)만 남기기"""
    return messages[:1] + messages[1:][-(turns * 2 + 1):]


def retry_after(err):
    """429 응답의 retry-after(초). 없으면 기본값"""
    try:
        return float(err.response.headers.get("retry-after", DEFAULT_WAIT))
    except (AttributeError, TypeError, ValueError):
        return DEFAULT_WAIT


def complete(messages, temperature, models=MODELS):
    """모델을 차례로 시도해서 (모델, 답변) 반환. 전부 실패하면 LLMUnavailable"""
    reasons = []
    for m in models:
        if blocked_until.get(m["id"], 0) > time.time():
            reasons.append(f"{m['label']}: 한도 대기 중")
            continue
        history = trim(messages)
        for attempt in range(2):          # 입력이 너무 길면 기록을 더 줄여서 한 번 더
            try:
                res = client.chat.completions.create(
                    model=m["id"], messages=history, temperature=temperature,
                    max_tokens=MAX_TOKENS, **m["extra"])
                answer = (res.choices[0].message.content or "").strip()
                if res.usage:
                    usage_log.append((m["label"], res.usage.prompt_tokens, res.usage.completion_tokens))
                if answer:
                    return m, answer
                reasons.append(f"{m['label']}: 빈 답변")
                break
            except groq.RateLimitError as e:          # 분당/하루 한도 → 이 모델은 잠시 쉬고 다음 모델
                blocked_until[m["id"]] = time.time() + retry_after(e)
                reasons.append(f"{m['label']}: 한도 초과")
                break
            except groq.BadRequestError as e:         # 대화가 길어 입력 초과 → 최근 1턴만 남기고 재시도
                if attempt == 0 and "context" in str(e).lower():
                    history = trim(messages, turns=1)
                    continue
                reasons.append(f"{m['label']}: 요청 오류")
                break
            except groq.AuthenticationError:          # 키 문제는 다른 모델도 똑같이 실패
                raise LLMUnavailable("API 키가 올바르지 않습니다 (.env의 GROQ_API_KEY 확인)")
            except (groq.APIConnectionError, groq.APITimeoutError, groq.InternalServerError) as e:
                reasons.append(f"{m['label']}: {type(e).__name__}")
                break
    raise LLMUnavailable(" / ".join(reasons))


def generate(messages, persona, content, free=False):
    """(답변, 1단계 모델, 2단계 모델 또는 None). 실패하면 LLMUnavailable"""
    followup = len(messages) > 1   # 시스템 프롬프트 말고도 앞선 대화가 있음
    if not TWO_STEP:
        hint = style_hint(persona, followup, free)
        m, answer = complete(messages + [{"role": "user", "content": content + hint}],
                             persona["temperature"])
        return clean(answer), m, None

    # 1단계: 대화 기록(최종 답변들)은 그대로 쓰고 시스템 프롬프트만 분석용으로
    history = [{"role": "system", "content": _prompts["analysis"]}] + messages[1:]
    m1, analysis = complete(history + [{"role": "user", "content": content}], ANALYSIS_TEMPERATURE)
    # 2단계: 짧은 말투 바꿔 쓰기. 실패하면 1단계 해설이라도 보여 줌
    try:
        m2, answer = complete(
            [{"role": "system", "content": _prompts["rewrite"]},
             {"role": "user", "content": f"[손님 질문]\n{content}\n\n[해설]\n{clean(analysis)}"
              + ("\n\n(이어지는 대화이니 인사로 다시 시작하지 말 것)" if followup else "")}],
            persona["temperature"], models=REWRITE_MODELS)
        return clean(answer), m1, m2
    except LLMUnavailable:
        return clean(analysis), m1, None


def ask_llm(messages, persona, content, label=None):
    """질문 → 답변 출력. 성공했을 때만 대화 기록에 남김. 실패하면 False"""
    global last_model
    with thinking(persona):
        try:
            answer, model, _ = generate(messages, persona, content, free=label is None)
        except LLMUnavailable as e:
            console.print(Panel(f"{persona['tired']}\n\n[dim]{e}[/]", title=persona["name"],
                                title_align="left", border_style="grey50", padding=(1, 2)))
            return False

    if model["id"] != MODELS[0]["id"] and model["id"] != last_model:   # 예비 모델로 넘어가면 캐릭터 말투로 알림
        console.print(f"[dim italic]{persona['fallback']}  ({model['label']}로 답변)[/]")
    last_model = model["id"]

    messages.append({"role": "user", "content": content})
    messages.append({"role": "assistant", "content": answer})
    title = persona["name"] + (f" · {label}" if label else "")
    console.print(Panel(Markdown(answer), title=title, title_align="left",
                        border_style=persona["color"], padding=(1, 2)))
    return True
