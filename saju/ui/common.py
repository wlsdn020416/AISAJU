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


def interactive():
    """키를 하나씩 읽을 수 있는 진짜 터미널인지 (파이프 입력이면 False)"""
    return sys.stdin.isatty() and console.is_terminal


def pick(render, keys, cols, label, start=0):
    """카드 선택: 방향키 이동 + Enter, 숫자 키 바로 선택, q 종료.

    render(selected_index) -> 화면에 그릴 렌더러블
    터미널이 아니면(파이프 입력 등) 번호 입력 방식으로 동작.
    """
    if not interactive():
        console.print(render(None))
        quit_hint()
        return ask(f"[bold]{label}[/]", choices=keys, show_choices=False)

    import readchar
    from readchar import key as K
    from rich.console import Group
    from rich.live import Live

    help_line = Text.assemble(
        ("← → ↑ ↓", "bold"), (" 이동   ", "dim"), ("Enter", "bold"), (" 선택   ", "dim"),
        (f"1~{len(keys)}", "bold"), (" 바로 선택   ", "dim"), ("q", "bold"), (" 종료", "dim"),
    )
    view = lambda i: Group(render(i), Align.right(help_line))   # noqa: E731

    sel, n = start, len(keys)
    moves = {K.LEFT: -1, K.RIGHT: 1, K.UP: -cols, K.DOWN: cols}
    # auto_refresh: 키를 기다리는 동안에도 캐릭터 애니메이션이 움직이도록 계속 다시 그림
    with Live(view(sel), console=console, refresh_per_second=10, transient=True) as live:
        while True:
            k = readchar.readkey()
            if k in moves:
                nxt = sel + moves[k]
                if 0 <= nxt < n:
                    sel = nxt
            elif k in (K.ENTER, "\r", "\n", " "):
                break
            elif k in keys:
                sel = keys.index(k)
                break
            elif k.lower() in ("q",) or k in (K.ESC,):
                raise QuitApp
            live.update(view(sel), refresh=True)
    console.print(render(sel))   # 고른 상태로 화면에 남기기
    return keys[sel]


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
