from dotenv import load_dotenv
from pathlib import Path
from datetime import date
import json, os, re, sys

from groq import Groq
from rich.console import Console, Group
from rich.panel import Panel
from rich.columns import Columns
from rich.table import Table
from rich.text import Text
from rich.align import Align
from rich.markdown import Markdown

from saju_calc import calc_saju, GAN_WX, ZHI_WX
from saju_data import KNOWLEDGE
from personas import PERSONAS, TOPICS

sys.stdout.reconfigure(encoding="utf-8")
load_dotenv(Path(__file__).with_name(".env"))
client = Groq(api_key=os.getenv("GROQ_API_KEY"))
console = Console()

WX_COLOR = {"목": "green", "화": "red", "토": "yellow", "금": "white", "수": "blue"}
MODEL = "openai/gpt-oss-120b"
QUIT_WORDS = {"종료", "q", "exit"}


# ───────────────────────── 공통 입력 (모든 화면에서 종료 가능) ─────────────────────────
class QuitApp(Exception):
    pass


def quit_hint():
    """화면 우측 하단에 흐릿하게 종료 안내"""
    console.print(Text("종료하려면 q 또는 '종료' 입력", style="dim italic"), justify="right")


def ask(label, choices=None, default=None, show_choices=True):
    """종료어를 입력하면 QuitApp, choices가 있으면 그 안에서만 받음"""
    suffix = ""
    if choices and show_choices:
        suffix += f" [magenta]\\[{'/'.join(choices)}][/]"
    if default:
        suffix += f" [cyan]({default})[/]"
    while True:
        raw = console.input(f"{label}{suffix}: ").strip()
        if raw.lower() in QUIT_WORDS:
            raise QuitApp
        if not raw and default is not None:
            return default
        if choices and raw not in choices:
            console.print(f"  [red]{' / '.join(choices)} 중에서 골라주세요[/]")
            continue
        return raw


# ───────────────────────── 반응형 레이아웃 도우미 ─────────────────────────
GAP = 2


def fit(n_max, min_w, max_w):
    """현재 터미널 폭에 들어가는 (칸 수, 카드 폭) 계산"""
    usable = console.width - 2
    cols = max(1, min(n_max, (usable + GAP) // (min_w + GAP)))
    rows = -(-n_max // cols)            # 줄 수 (올림)
    cols = -(-n_max // rows)            # 줄마다 고르게: 5개면 4+1 대신 3+2
    width = max(min_w, min(max_w, (usable - GAP * (cols - 1)) // cols))
    return cols, width


def grid_of(cards, cols):
    """카드를 cols 칸짜리 격자로 배치"""
    grid = Table.grid(padding=(0, GAP))
    for _ in range(cols):
        grid.add_column()
    for i in range(0, len(cards), cols):
        row = cards[i:i + cols]
        grid.add_row(*row, *[""] * (cols - len(row)))
    return Align.center(grid)


# ───────────────────────── 화면 1: 타이틀 + 분석가 선택 ─────────────────────────
# 큰 글자 (ANSI Shadow 스타일), 글자별로 6줄
LETTERS = {
    "A": [" █████╗ ", "██╔══██╗", "███████║", "██╔══██║", "██║  ██║", "╚═╝  ╚═╝"],
    "I": ["██╗", "██║", "██║", "██║", "██║", "╚═╝"],
    "S": ["███████╗", "██╔════╝", "███████╗", "╚════██║", "███████║", "╚══════╝"],
    "J": ["     ██╗", "     ██║", "     ██║", "██   ██║", "╚█████╔╝", " ╚════╝ "],
    "U": ["██╗   ██╗", "██║   ██║", "██║   ██║", "██║   ██║", "╚██████╔╝", " ╚═════╝ "],
}

# 작은 글자 (2줄 반블록), 중간 폭 터미널용
SMALL = {
    "A": ["▄▀█", "█▀█"],
    "I": ["█", "█"],
    "S": ["█▀", "▄█"],
    "J": ["  █", "█▄█"],
    "U": ["█ █", "█▄█"],
}


def banner(word, colors, font=LETTERS, gap=""):
    """글자를 이어 붙여 큰 글씨 Text 생성 (colors: 글자마다 색)"""
    text = Text()
    for row in range(len(font[word[0]])):
        for i, (ch, color) in enumerate(zip(word, colors)):
            text.append((gap if i else "") + font[ch][row], style=f"bold {color}")
        text.append("\n")
    text.rstrip()
    return text


def show_title():
    console.clear()
    colors = ["bright_cyan", "bright_cyan"] + ["bright_yellow"] * 4   # AI / SAJU 색 구분
    if console.width >= 50:      # 넓음: 6줄 큰 글씨
        title = banner("AISAJU", colors)
    elif console.width >= 26:    # 중간: 2줄 작은 글씨
        title = banner("AISAJU", colors, font=SMALL, gap=" ")
    else:                        # 아주 좁음: 한 줄 텍스트
        title = Text.assemble(("A I ", "bold bright_cyan"), ("S A J U", "bold bright_yellow"))
    sub = Text("사주 상담소에 오신 것을 환영합니다", style="dim", justify="center")
    console.print(Panel(Group(Align.center(title), Text(""), sub),
                        border_style="yellow", padding=(1, 2)))


def choose_persona():
    cols, width = fit(2, 30, 46)   # 넓으면 2x2, 좁으면 1열
    cards = []
    for key, p in PERSONAS.items():
        body = Group(
            Align.center(Text(p["art"].strip("\n"), style=p["color"])),  # 그림 모양 유지한 채 가운데
            Text(""),
            Text(p["name"], style=f"bold {p['color']}", justify="center"),
            Text(p["desc"], style="dim", justify="center"),
        )
        cards.append(Panel(body, title=f"[bold] {key} [/]", border_style=p["color"],
                           width=width, padding=(0, 1)))
    console.print(grid_of(cards, cols))
    quit_hint()
    key = ask("[bold]상담받을 분석가 번호[/]", choices=list(PERSONAS), show_choices=False)
    return PERSONAS[key]


# ───────────────────────── 화면 2: 출생 정보 입력 ─────────────────────────
def ask_birth(persona):
    c = persona["color"]
    console.clear()
    console.print(Panel(
        Columns([Text(persona["art"].strip("\n"), style=c),
                 Text(f"\n\n{persona['greet']}", style=f"bold {c}")]),
        title=persona["name"], border_style=c))
    console.print(Panel("[bold]출생 정보를 입력해 주세요[/]\n"
                        "[dim]태어난 시각을 모르면 엔터만 누르면 됩니다[/]",
                        title="📜 생년월일", border_style="yellow"))
    quit_hint()
    short = console.width < 50
    L = {
        "date": "  생년월일" + ("" if short else " [dim](YYYY-MM-DD)[/]"),
        "time": "  시각" + (" [dim](엔터=모름)[/]" if short else " [dim](HH:MM, 모르면 엔터)[/]"),
    }

    while True:
        s = ask(L["date"])
        if re.fullmatch(r"\d{4}-\d{1,2}-\d{1,2}", s):
            y, m, d = map(int, s.split("-"))
            try:
                date(y, m, d)  # 없는 날짜(2월 30일 등) 걸러내기
                break
            except ValueError:
                pass
        console.print("  [red]예: 1998-03-05 형식으로 입력해 주세요[/]")

    while True:
        t = ask(L["time"], default="")
        if not t:
            hh, mm = None, 0
            break
        if re.fullmatch(r"\d{1,2}:\d{2}", t):
            hh, mm = map(int, t.split(":"))
            if hh < 24 and mm < 60:
                break
        console.print("  [red]예: 14:30 형식으로 입력해 주세요[/]")

    cal = ask("  양력/음력", choices=["양력", "음력"], default="양력")
    leap = cal == "음력" and ask("  윤달인가요", choices=["y", "n"], default="n") == "y"
    gender = ask("  성별", choices=["남", "여"])
    return dict(year=y, month=m, day=d, hour=hh, minute=mm,
                lunar=cal == "음력", leap=leap, male=gender == "남")


# ───────────────────────── 화면 3: 사주 원국 + 오행 그래프 ─────────────────────────
def colored(ch, wx):
    return Text(ch, style=f"bold {WX_COLOR[wx]}")


def show_saju(saju):
    pillars = saju["사주"]
    order = [k for k in ("시주", "일주", "월주", "년주") if k in pillars]  # 전통 표기: 오른쪽부터 년주

    w = console.width
    narrow = w < 50                       # 좁으면 글자 붙이고 짧은 이름
    show_label = w >= 36                  # 아주 좁으면 왼쪽 행 이름 생략
    pad = 3 if w >= 135 else 1        # 오행·현재운이 옆에 들어갈 여유가 있을 때만 넓게
    table = Table(show_header=True, header_style="bold", box=None, padding=(0, pad))
    if show_label:
        table.add_column("", style="dim", no_wrap=True)
    for k in order:
        table.add_column(k, justify="center")

    rows = {"십신": [], "천간": [], "지지": [], ("지장" if narrow else "지장간"): []}
    jijang = list(rows)[-1]
    sp = "" if narrow else " "
    for k in order:
        p = pillars[k]
        hanja = p["간지"][-3:-1]          # '무인(戊寅)' -> '戊寅'
        hangul = p["간지"][:2]
        ss = "나" if narrow and p["천간십신"].startswith("일간") else p["천간십신"]
        rows["십신"].append(Text(ss, style="dim"))
        rows["천간"].append(colored(f"{hanja[0]}{sp}{hangul[0]}", GAN_WX[hanja[0]]))
        rows["지지"].append(colored(f"{hanja[1]}{sp}{hangul[1]}", ZHI_WX[hanja[1]]))
        sep = "," if w >= 120 else "\n"  # 좁으면 세로로 쌓기
        rows[jijang].append(Text(sep.join(p["지장간십신"]), style="dim"))
    for name, cells in rows.items():
        table.add_row(*([name] if show_label else []), *cells)

    bars = Table(box=None, show_header=False, padding=(0, 1))
    for wx, n in saju["오행개수"].items():
        bars.add_row(colored(wx, wx), Text("█" * (n * 3) or "·", style=WX_COLOR[wx]), str(n))

    now = saju["현재운"]
    info = Text.assemble(
        ("일간  ", "dim"), (saju["일간"], "bold"), "\n",
        ("세운  ", "dim"), (f"{now['올해 세운']} ({now['세운 천간십신']})", "bold"), "\n",
        ("대운  ", "dim"), (now["현재 대운"], "bold"),
    )
    side = Group(Panel(bars, title="오행", border_style="dim", expand=False),
                 Panel(info, title="현재운", border_style="dim", expand=False))
    console.print(Panel(Columns([table, side], padding=(0, 2)),
                        title="🔮 사주 원국", border_style="yellow"))


# ───────────────────────── 화면 4: 주제 메뉴 ─────────────────────────
def choose_topic():
    cols, width = fit(5, 12, 20)   # 넓으면 5칸 한 줄, 좁으면 여러 줄
    cards = [
        Panel(Text.assemble((t["hanja"], f"bold {t['color']}"), "\n", (t["name"], t["color"]),
                            justify="center"),
              title=f"[bold]{k}[/]", border_style=t["color"], width=width, padding=(1, 1))
        for k, t in TOPICS.items()
    ]
    console.print(grid_of(cards, cols))
    quit_hint()
    key = ask("[bold]무엇이 궁금하신가요?[/]", choices=list(TOPICS), show_choices=False)
    return TOPICS[key]


# ───────────────────────── LLM 대화 ─────────────────────────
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


# ───────────────────────── 메인 흐름 ─────────────────────────
def main():
    show_title()
    persona = choose_persona()
    birth = ask_birth(persona)
    saju = calc_saju(**birth)

    console.clear()
    show_saju(saju)
    messages = [{"role": "system", "content": build_system(persona, saju)}]

    topic = choose_topic()
    ask_llm(messages, persona, topic["ask"], label=topic["name"])

    console.print("[dim]이제 자유롭게 물어보세요.  메뉴: 주제 다시 고르기 · 사주: 원국 다시 보기[/]")
    quit_hint()
    while True:
        try:
            q = ask("\n[bold]나[/]")
        except QuitApp:  # 대화 중 종료는 캐릭터가 작별 인사
            ask_llm(messages, persona, "(손님이 이제 일어나려 한다. 캐릭터답게 짧게 작별 인사를 해라.)")
            break
        if q == "메뉴":
            console.clear()
            show_saju(saju)
            topic = choose_topic()
            ask_llm(messages, persona, topic["ask"], label=topic["name"])
            quit_hint()
        elif q == "사주":
            show_saju(saju)
            quit_hint()
        elif q:
            ask_llm(messages, persona, q)


if __name__ == "__main__":
    try:
        main()
    except (QuitApp, KeyboardInterrupt, EOFError):
        console.print("\n[dim]상담을 마칩니다.[/]")
