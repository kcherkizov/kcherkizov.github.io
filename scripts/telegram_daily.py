import os
import json
import datetime
import urllib.request

films = [
    ("Big Buck Bunny", "Анимационная комедия о добром кролике.", "big-buck-bunny"),
    ("Sintel", "Приключение девушки и дракона.", "sintel"),
    ("Tears of Steel", "Фантастика о будущем и роботах.", "tears-of-steel"),
    ("Elephants Dream", "Путешествие в загадочный механический мир.", "elephants-dream"),
    ("Весна (Spring)", "Анимационное фэнтези о древних духах.", "spring"),
]
token = os.environ.get("TELEGRAM_BOT_TOKEN")
if not token:
    raise SystemExit("Configure TELEGRAM_BOT_TOKEN in repository Actions secrets.")
name, description, slug = films[datetime.datetime.now(datetime.timezone.utc).date().toordinal() % len(films)]
url = f"https://cinevo-891.pages.dev/films/{slug}.html?utm_source=telegram&utm_medium=social&utm_campaign=daily"
payload = json.dumps({"chat_id": "@cinevo_online", "text": f"🍿 ФИЛЬМ ДНЯ | CINEVO\n\n🎬 {name}\n{description}\n\nСмотреть бесплатно:\n{url}\n\nПриятного просмотра! 💜"}).encode()
request = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", data=payload, headers={"Content-Type": "application/json"})
try:
    with urllib.request.urlopen(request, timeout=30) as response:
        if not json.load(response).get("ok"):
            raise SystemExit("Telegram rejected the message.")
except Exception:
    raise SystemExit("Telegram request failed. Check bot token and channel posting permission.") from None
print("Film post published.")
