"""LLM 상담: 시스템 프롬프트 구성 + Groq 호출 (모델 폴백 + 토큰 절약)"""
import json
import os
import time
from pathlib import Path

import groq
from dotenv import load_dotenv
from rich.markdown import Markdown
from rich.panel import Panel

from .knowledge import KNOWLEDGE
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
MAX_TOKENS = 1200        # 답변(+추론) 최대 길이
HISTORY_TURNS = 4        # 시스템 프롬프트 외에 최근 몇 번의 문답만 보낼지
DEFAULT_WAIT = 60        # retry-after 헤더가 없을 때 쉬는 시간(초)

blocked_until = {}       # 한도 걸린 모델 → 다시 써도 되는 시각
last_model = None        # 직전에 답한 모델 (바뀌면 안내)


class LLMUnavailable(Exception):
    """모든 모델이 실패: 화면에 안내만 하고 대화는 계속"""


def build_system(persona, saju):
    data = json.dumps(saju, ensure_ascii=False, separators=(",", ":"))   # 들여쓰기 없이 → 토큰 절약
    return (
        f"[캐릭터]\n{persona['prompt']}\n"
        "어떤 질문을 받아도 이 캐릭터의 말투와 성격을 끝까지 유지한다.\n\n"
        "[규칙]\n"
        "- 마크다운(별표, 샵, 표)은 쓰지 않고 한국어로 답한다.\n"
        "- 사주 간지는 절대 새로 계산하지 말고 아래 [사주 데이터]만 근거로 해석한다.\n"
        "- 십신은 데이터에 적힌 값만 인용하고, 올해·요즘 운은 [사주 데이터]의 '현재운'을 근거로 말한다.\n"
        "- 오행이 서로 돕는지 누르는지는 반드시 '일간기준 오행관계'를 보고 말한다.\n"
        "- 작은따옴표나 큰따옴표로 단어를 감싸는 표현을 남발하지 않는다.\n"
        "- 한 번에 5~8문장 안쪽으로 답한다.\n"
        "- 건강·투자·법률처럼 중요한 결정은 전문가 상담을 권한다.\n\n"
        f"[사주 데이터]\n{data}\n\n[기초 지식]\n{KNOWLEDGE}"
    )


def trim(messages, turns=HISTORY_TURNS):
    """시스템 프롬프트 + 최근 turns번의 문답(+이번 질문)만 남기기"""
    return messages[:1] + messages[1:][-(turns * 2 + 1):]


def retry_after(err):
    """429 응답의 retry-after(초). 없으면 기본값"""
    try:
        return float(err.response.headers.get("retry-after", DEFAULT_WAIT))
    except (AttributeError, TypeError, ValueError):
        return DEFAULT_WAIT


def complete(messages, temperature):
    """모델을 차례로 시도해서 (모델, 답변) 반환. 전부 실패하면 LLMUnavailable"""
    reasons = []
    for m in MODELS:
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


def ask_llm(messages, persona, content, label=None):
    """질문 → 답변 출력. 성공했을 때만 대화 기록에 남김. 실패하면 False"""
    global last_model
    with thinking(persona):
        try:
            model, answer = complete(messages + [{"role": "user", "content": content}],
                                     persona["temperature"])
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
