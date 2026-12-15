"""README용 터미널 스크린샷(SVG) 생성: python docs/make_screenshots.py

실제 화면 함수를 그대로 그리고, 입력은 미리 정한 값으로 대신 넣는다.
마지막 대화 화면은 Groq API를 실제로 호출한다.
"""
import contextlib
import html
import re
import sys
from pathlib import Path

from rich.align import Align
from rich.cells import cell_len
from rich.text import Text

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from saju.ui import common, screens                      # noqa: E402
from saju.ui import show_title, choose_persona, ask_birth, show_saju, choose_topic  # noqa: E402
from saju.calc import calc_saju                          # noqa: E402
from saju import llm                                     # noqa: E402
from saju.llm import build_system, ask_llm               # noqa: E402

OUT = ROOT / "docs" / "images"
OUT.mkdir(parents=True, exist_ok=True)

console = common.console
console.record = True
console.width = 100
console.height = 60   # 그림 빠지는 compact 모드가 되지 않게
console.clear = lambda *a, **k: None    # 녹화 중엔 화면 지우기 생략
console.status = lambda *a, **k: contextlib.nullcontext()   # 로딩 스피너가 녹화되지 않게

# 사용자가 입력하는 값 (순서대로)
INPUTS = iter(["3", "1998-03-05", "14:30", "양력", "여", "2", "1"])


def fake_ask(label, choices=None, default=None, show_choices=True):
    value = next(INPUTS)
    console.print(f"{label}: [bold white]{value}[/]")
    return value


def fake_pick(render, keys, cols, label):
    """방향키로 고른 상태(선택 카드 강조 + 조작 안내)를 그대로 그림"""
    value = next(INPUTS)
    help_line = Text.assemble(
        ("← → ↑ ↓", "bold"), (" 이동   ", "dim"), ("Enter", "bold"), (" 선택   ", "dim"),
        (f"1~{len(keys)}", "bold"), (" 바로 선택   ", "dim"), ("q", "bold"), (" 종료", "dim"))
    console.print(render(keys.index(value)))
    console.print(Align.right(help_line))
    return value


screens.ask = fake_ask
screens.pick = fake_pick
llm.thinking = lambda persona: contextlib.nullcontext()   # 생각 중 애니메이션 녹화 안 함


CHAR_W = 12.2   # rich SVG 한 칸 폭(px)


def fix_wide_chars(svg):
    """rich는 textLength를 글자 수로 계산해서 한글(2칸)이 반쯤 찌그러짐 → 칸 수로 다시 계산"""
    def repl(m):
        cells = cell_len(html.unescape(m.group(3)))
        return f'{m.group(1)}textLength="{cells * CHAR_W:.1f}"{m.group(2)}>{m.group(3)}</text>'
    return re.sub(r'(<text[^>]*?)textLength="[\d.]+"([^>]*)>([^<]*)</text>', repl, svg)


def save(name):
    path = OUT / f"{name}.svg"
    svg = console.export_svg(title="AISAJU")      # 내보낸 뒤 녹화 버퍼 비움
    path.write_text(fix_wide_chars(svg), encoding="utf-8")
    print(f"saved {path.relative_to(ROOT)}", file=sys.__stderr__)


show_title()
persona = choose_persona()
save("01_select")

birth = ask_birth(persona)
save("02_birth")

saju = calc_saju(**birth)
show_saju(saju)
topic = choose_topic()
save("03_saju")

messages = [{"role": "system", "content": build_system(persona, saju)}]
console.print(f"[bold]나[/]: {topic['ask']}")
ask_llm(messages, persona, topic["ask"], label=topic["name"])
screens.choose_action()
save("04_chat")
