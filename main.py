"""AISAJU 실행: python main.py"""
from saju.calc import calc_saju
from saju.llm import build_system, ask_llm
from saju.ui import (console, ask, quit_hint, QuitApp,
                     show_title, choose_persona, ask_birth, show_saju, choose_topic)

FAREWELL = "(손님이 이제 일어나려 한다. 캐릭터답게 짧게 작별 인사를 해라.)"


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
            ask_llm(messages, persona, FAREWELL)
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
