"""공통: 콘솔, 입력(모든 화면에서 종료 가능), 반응형 격자"""
import sys

from rich.align import Align
from rich.console import Console
from rich.table import Table
from rich.text import Text

sys.stdout.reconfigure(encoding="utf-8")
console = Console()

QUIT_WORDS = {"종료", "q", "exit"}
GAP = 2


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
