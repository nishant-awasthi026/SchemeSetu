"""Terminal chat for quick testing — the original app.py flow (input -> retreive -> LLM stream).

    py -3.12 cli.py
"""
import sys

from schemas.chat import ChatRequest
from Services.chat import chat_stream
from Services.rag import ensure_seeded


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ensure_seeded()
    history: list[dict] = []
    print("SchemeSetu — ask about any government scheme (Ctrl+C to quit)\n")
    while True:
        try:
            inputData = input("you > ").strip()
        except (KeyboardInterrupt, EOFError):
            print()
            break
        if not inputData:
            continue
        answer = []
        print("setu > ", end="", flush=True)
        for event in chat_stream(ChatRequest(message=inputData, history=history[-10:])):
            if event["type"] == "token":
                answer.append(event["content"])
                print(event["content"], end="", flush=True)
            elif event["type"] == "error":
                print(f"\n[error] {event['message']}")
        print("\n")
        history += [{"role": "user", "content": inputData}, {"role": "assistant", "content": "".join(answer)}]


if __name__ == "__main__":
    main()
