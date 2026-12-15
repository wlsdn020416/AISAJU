"""AISAJU 실행: python main.py"""
from saju.calc import calc_saju
from saju.llm import build_system, ask_llm
from saju.ui import (console, ask, quit_hint, QuitApp, interactive,
                     show_title, choose_persona, ask_birth, show_saju, choose_topic, choose_action)

FAREWELL = "(손님이 이제 일어나려 한다. 캐릭터답게 짧게 작별 인사를 해라.)"


def new_topic(messages, persona, saju):
    console.clear()
    show_saju(saju)
    topic = choose_topic()
    ask_llm(messages, persona, topic["ask"], label=topic["name"])


def handle_text(q, messages, persona, saju):
    """직접 입력한 문장 처리 (메뉴/사주 명령어도 지원)"""
    if q == "메뉴":
        new_topic(messages, persona, saju)
    elif q == "사주":
        show_saju(saju)
    elif q:
        ask_llm(messages, persona, q)


def chat_with_menu(messages, persona, saju):
    """답변 후마다 방향키 메뉴: 질문하기 / 다른 주제 / 사주 보기 / 종료"""
    while True:
        action = choose_action()
        if action == "1":
            q = ask("[bold]나[/] [dim](빈 칸으로 Enter = 메뉴로)[/]")
            handle_text(q, messages, persona, saju)
        elif action == "2":
            new_topic(messages, persona, saju)
        elif action == "3":
            show_saju(saju)
        else:
            raise QuitApp


def chat_with_text(messages, persona, saju):
    """터미널이 아닐 때(파이프 입력 등): 문장 입력만으로 진행"""
    console.print("[dim]이제 자유롭게 물어보세요.  메뉴: 주제 다시 고르기 · 사주: 원국 다시 보기[/]")
    quit_hint()
    while True:
        handle_text(ask("\n[bold]나[/]"), messages, persona, saju)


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

    try:
        (chat_with_menu if interactive() else chat_with_text)(messages, persona, saju)
    except QuitApp:  # 대화 중 종료는 캐릭터가 작별 인사
        ask_llm(messages, persona, FAREWELL)


if __name__ == "__main__":
    try:
        main()
    except (QuitApp, KeyboardInterrupt, EOFError):
        console.print("\n[dim]상담을 마칩니다.[/]")
