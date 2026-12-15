"""LLM 상담: 시스템 프롬프트 구성 + Groq 호출"""
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq
from rich.markdown import Markdown
from rich.panel import Panel

from .knowledge import KNOWLEDGE
from .ui import console

load_dotenv(Path(__file__).resolve().parents[1] / ".env")   # 프로젝트 루트의 .env
client = Groq(api_key=os.getenv("GROQ_API_KEY"))
MODEL = "openai/gpt-oss-120b"


def build_system(persona, saju):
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
        f"[사주 데이터]\n{json.dumps(saju, ensure_ascii=False, indent=2)}\n\n[기초 지식]\n{KNOWLEDGE}"
    )


def ask_llm(messages, persona, content, label=None):
    messages.append({"role": "user", "content": content})
    with console.status(f"[{persona['color']}]{persona['name']}이(가) 사주를 들여다보는 중...[/]",
                        spinner="moon"):
        res = client.chat.completions.create(
            model=MODEL, messages=messages, temperature=persona["temperature"])
    answer = res.choices[0].message.content
    messages.append({"role": "assistant", "content": answer})
    title = persona["name"] + (f" · {label}" if label else "")
    console.print(Panel(Markdown(answer), title=title, title_align="left",
                        border_style=persona["color"], padding=(1, 2)))
