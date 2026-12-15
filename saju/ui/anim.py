"""캐릭터 움직임: 아스키 아트 일부 글자를 바꿔 끼우는 프레임 애니메이션"""
import time
from contextlib import contextmanager

from rich.console import Group
from rich.live import Live
from rich.text import Text

from .common import console, interactive

FPS = 5   # 초당 프레임


def frame_texts(persona, kind):
    """persona[kind]의 프레임 정의 → 그림 문자열 목록"""
    art = persona["art"].strip("\n")
    out = []
    for swaps in persona[kind]["frames"]:
        a = art
        for old, new in swaps:
            a = a.replace(old, new)
        out.append(a)
    return out


class Character:
    """그릴 때마다 현재 시각에 맞는 프레임을 보여 주는 렌더러블 (Live가 계속 다시 그림)"""

    def __init__(self, persona, kind="idle", style=None):
        self.frames = frame_texts(persona, kind)
        self.seq = persona[kind]["seq"]
        self.style = style or persona["color"]

    def __rich__(self):
        i = self.seq[int(time.monotonic() * FPS) % len(self.seq)]
        return Text(self.frames[i], style=self.style)


class Dots:
    """생각 중... 점 세 개 반복"""

    def __init__(self, text, style):
        self.text, self.style = text, style

    def __rich__(self):
        n = int(time.monotonic() * 3) % 4
        return Text(f"{self.text}{'.' * n}{' ' * (3 - n)}", style=self.style)


@contextmanager
def thinking(persona):
    """LLM 답변을 기다리는 동안 캐릭터가 말하는 동작 + 생각 중 표시"""
    if not interactive():
        with console.status(f"{persona['name']}이(가) 사주를 들여다보는 중..."):
            yield
        return
    view = Group(Character(persona, "talk"), Text(""),
                 Dots(f"{persona['name']}이(가) 사주를 들여다보는 중", f"bold {persona['color']}"))
    with Live(view, console=console, refresh_per_second=FPS * 2, transient=True):
        yield
