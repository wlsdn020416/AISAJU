"""화면: 분석가 선택 → 출생 정보 입력 → 사주 원국 → 주제 선택"""
import re
from datetime import date

from rich import box
from rich.align import Align
from rich.columns import Columns
from rich.console import Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from ..calc import GAN_WX, ZHI_WX
from ..knowledge import easy_summary
from ..personas import PERSONAS, TOPICS
from .common import console, ask, quit_hint, fit, grid_of, pick
from .anim import Character

WX_COLOR = {"목": "green", "화": "red", "토": "yellow", "금": "white", "수": "blue"}


def card_style(i, sel, color, key):
    """선택 상태에 따른 카드 테두리: 선택=굵은 테두리+화살표, 나머지=흐리게"""
    if sel is None:                       # 번호 입력 모드: 전부 보통
        return dict(border_style=color, box=box.ROUNDED, title=f"[bold] {key} [/]")
    if i == sel:
        return dict(border_style=f"bold {color}", box=box.HEAVY,
                    title=f"[bold {color}] ▶ {key} ◀ [/]")
    return dict(border_style="grey35", box=box.ROUNDED, title=f"[grey50] {key} [/]")


# ───────────────────────── 분석가 선택 ─────────────────────────
def choose_persona():
    cols, width = fit(2, 30, 46)   # 넓으면 2x2, 좁으면 1열
    rows = -(-len(PERSONAS) // cols)
    compact = console.size.height < rows * 13 + 3   # 세로가 모자라면 그림 빼고 이름·소개만

    def render(sel):
        cards = []
        for i, (key, p) in enumerate(PERSONAS.items()):
            dim = sel is not None and i != sel
            if sel is not None and i == sel:
                art = Character(p, "idle")           # 고른 캐릭터만 움직임
            else:
                art = Text(p["art"].strip("\n"), style="grey50" if dim else p["color"])
            body = Group(
                *([] if compact else [Align.center(art), Text("")]),
                Text(p["name"], style="grey50" if dim else f"bold {p['color']}", justify="center"),
                Text(p["desc"], style="dim", justify="center"),
            )
            cards.append(Panel(body, width=width, padding=(0, 1),
                               **card_style(i, sel, p["color"], key)))
        return grid_of(cards, cols)

    key = pick(render, list(PERSONAS), cols, "상담받을 분석가 번호")
    return PERSONAS[key]


# ───────────────────────── 출생 정보 입력 ─────────────────────────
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


# ───────────────────────── 사주 원국 + 오행 그래프 ─────────────────────────
def colored(ch, wx):
    return Text(ch, style=f"bold {WX_COLOR[wx]}")


def show_saju(saju):
    pillars = saju["사주"]
    order = [k for k in ("시주", "일주", "월주", "년주") if k in pillars]  # 전통 표기: 오른쪽부터 년주

    w = console.width
    narrow = w < 50                       # 좁으면 글자 붙이고 짧은 이름
    show_label = w >= 36                  # 아주 좁으면 왼쪽 행 이름 생략
    pad = 3 if w >= 135 else 1            # 오행·현재운이 옆에 들어갈 여유가 있을 때만 넓게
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
        ("나        ", "dim"), (saju["일간"], "bold"), "\n",
        ("올해 흐름 ", "dim"), (f"{now['올해 세운']} ({now['세운 천간십신']})", "bold"), "\n",
        ("10년 흐름 ", "dim"), (now["현재 대운"], "bold"),
    )
    side = Group(Panel(bars, title="오행", border_style="dim", expand=False),
                 Panel(info, title="현재운", border_style="dim", expand=False))
    console.print(easy_card(saju))
    console.print(Panel(Columns([table, side], padding=(0, 2)),
                        title="🔮 사주 원국", border_style="yellow"))


def easy_card(saju):
    """사주를 몰라도 읽을 수 있는 한눈 요약 카드"""
    e = easy_summary(saju)
    grid = Table.grid(padding=(0, 2))
    grid.add_column(style="bold bright_yellow", no_wrap=True)
    grid.add_column(overflow="fold")      # 좁으면 잘리지 않고 다음 줄로
    grid.add_row("나는", e["나는"])
    grid.add_row("많은 기운", "\n".join(e["많은 기운"]))
    grid.add_row("부족한 기운", "\n".join(e["부족한 기운"]))
    grid.add_row("올해 키워드", e["올해 키워드"])
    grid.add_row("행운 아이템", e["행운 아이템"])
    pad = (1, 2) if console.width >= 50 else (0, 1)
    return Panel(grid, title="한눈에 보는 나", title_align="left",
                 border_style="bright_yellow", padding=pad)


# ───────────────────────── 주제 메뉴 ─────────────────────────
def choose_topic():
    cols, width = fit(5, 12, 20)   # 넓으면 5칸 한 줄, 좁으면 여러 줄

    def render(sel):
        cards = []
        for i, (k, t) in enumerate(TOPICS.items()):
            c = "grey50" if sel is not None and i != sel else t["color"]
            body = Text.assemble((t["hanja"], f"bold {c}"), "\n", (t["name"], c), justify="center")
            cards.append(Panel(body, width=width, padding=(1, 1),
                               **card_style(i, sel, t["color"], k)))
        return grid_of(cards, cols)

    key = pick(render, list(TOPICS), cols, "무엇이 궁금하신가요?")
    return TOPICS[key]


# ───────────────────────── 대화 메뉴 (답변 후) ─────────────────────────
ACTIONS = {
    "1": ("질문하기", "직접 물어보기", "bright_white"),
    "2": ("다른 주제", "성격·연애·재물…", "bright_magenta"),
    "3": ("사주 보기", "원국 다시 보기", "bright_yellow"),
    "4": ("종료", "상담 끝내기", "bright_red"),
}


def choose_action():
    cols, width = fit(4, 16, 22)

    def render(sel):
        cards = []
        for i, (k, (name, desc, color)) in enumerate(ACTIONS.items()):
            c = "grey50" if sel is not None and i != sel else color
            body = Text.assemble((name, f"bold {c}"), "\n", (desc, "dim"), justify="center")
            cards.append(Panel(body, width=width, **card_style(i, sel, color, k)))
        return grid_of(cards, cols)

    return pick(render, list(ACTIONS), cols, "다음엔 무엇을 할까요?")
