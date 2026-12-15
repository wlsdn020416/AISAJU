"""타이틀 화면: AISAJU 큰 글씨 (터미널 폭에 따라 3단계)"""
from rich.align import Align
from rich.console import Group
from rich.panel import Panel
from rich.text import Text

from .common import console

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
