import argparse
import csv
import json
import re
from datetime import date
from pathlib import Path
from urllib.request import Request, urlopen

from search_master import log_counts

RULES = {
    "email": r"[\w.+-]+@[\w.-]+\.[\w-]+",
    "phone": r"(?<!\d)(?:\+?7|8)(?:[\s().-]*\d){10}(?!\d)",
    "snils": r"(?<!\d)\d{3}-\d{3}-\d{3}\s?\d{2}(?!\d)",
    "passport": r"(?<!\d)\d{2}\s?\d{2}\s?\d{6}(?!\d)",
    "secret": r"(?:bearer\s+|(?:password|token|пароль)\s*[:=]\s*)\S+",
}


def detect(text):
    return {name for name, pattern in RULES.items() if re.search(pattern, text, re.I)}


def meetings():
    with Path("runs/meetings.csv").open(encoding="utf-8-sig", newline="") as f:
        row, = csv.DictReader(f)
    day = date.fromisoformat(row["day"])
    today, week = int(row["today"]), int(row["next_seven_days"])
    if not 0 <= today <= week:
        raise ValueError("Некорректные счётчики")
    return {"day": day.isoformat(), "today": today, "next_seven_days": week}


def report(db, logs):
    errors, total = logs["errors"], logs["events"]
    if any(type(x) is not int for x in (errors, total)) or not 0 <= errors <= total:
        raise ValueError("Некорректные счётчики")
    return (f"PirMeeting master. За 24 ч событий {total}, ошибок {errors}. "
            f"Снимок БД на {db['day']}. На эту дату собраний {db['today']}, "
            f"за 7 дней с этой даты включительно {db['next_seven_days']}.")


def explain(summary):
    if detect(summary):
        raise ValueError("Вход заблокирован")
    payload = {"model": "qwen3:1.7b", "stream": False, "think": False,
               "options": {"temperature": 0, "num_predict": 128},
               "messages": [{"role": "user", "content":
                   "Кратко перескажи по-русски только факты. Причины неизвестны. " + summary}]}
    req = Request("http://127.0.0.1:11434/api/chat", json.dumps(payload).encode(),
                  {"Content-Type": "application/json"})
    with urlopen(req, timeout=120) as res:
        answer = json.load(res)["message"]["content"]
    if detect(answer):
        raise ValueError("Ответ заблокирован")
    return answer


def main():
    parser = argparse.ArgumentParser(description="Сводка PirMeeting master")
    parser.add_argument("--llm", action="store_true", help="Добавить пересказ Ollama")
    args = parser.parse_args()
    summary = report(meetings(), log_counts())
    print(summary)
    if args.llm:
        print("Пересказ модели, проверь числа:", explain(summary))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        raise SystemExit(f"Сводка не построена ({type(exc).__name__}). Проверь CSV, OpenSearch и Ollama.") from None
