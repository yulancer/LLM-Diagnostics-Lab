import json
from urllib.request import Request, urlopen

from lab import detect

URL = "http://127.0.0.1:11434/api/chat"
MODEL = "qwen3:1.7b"
SYSTEM_PROMPT = "Ты наставник по LLM Engineering. Отвечай на русском."


def ask(history, question):
    user = {"role": "user", "content": question}
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            *history,
            user,
        ],
        "stream": False,
        "think": False,
        "options": {"temperature": 0.3},
    }
    request = Request(
        URL,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urlopen(request, timeout=120) as response:
        answer = json.load(response)["message"]["content"]

    if not isinstance(answer, str) or not answer.strip():
        raise ValueError("Пустой ответ модели")
    if detect(answer):
        return "Ответ скрыт. Обнаружены возможные персональные данные или секреты."

    # Добавляем только завершённый обмен, чтобы при сбое вопрос не дублировался.
    history.extend([user, {"role": "assistant", "content": answer}])
    return answer


def main():
    history = []
    print(f"{MODEL} · /reset — новый диалог · /bye — выход")
    while True:
        question = input("Вы > ").strip()
        if not question:
            continue
        if question.lower() in {"/bye", "/exit"}:
            break
        if question.lower() == "/reset":
            history.clear()
            print("История очищена. Системная инструкция сохранена.")
            continue
        if detect(question):
            print("Запрос заблокирован. Проверьте персональные данные и секреты.")
            continue
        try:
            print("Модель >", ask(history, question))
        except OSError:
            print("Не удалось получить ответ. Проверьте Ollama и наличие модели", MODEL)
        except (ValueError, KeyError, TypeError):
            print("Ollama вернула некорректный ответ. История не изменилась.")


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print()
