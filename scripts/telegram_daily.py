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
day = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=3))).date()
base = "https://cinevo-891.pages.dev"
def link(slug):
    return f"{base}/films/{slug}.html?utm_source=telegram&utm_medium=social&utm_campaign=daily"
def button(title, url):
    return [{"text": title, "url": url}]
method = "sendMessage"
if day.weekday() in (2, 5):
    picks = [films[i] for i in ((0, 4) if day.weekday() == 5 else (1, 2, 3))]
    heading = "🍿 КИНО НА ВЫХОДНЫЕ" if day.weekday() == 5 else "✨ МИРЫ ФАНТАСТИКИ"
    message = heading + " | CINEVO\n\n" + "\n\n".join(f"🎬 {n}\n{d}" for n, d, _ in picks)
    keyboard = [button(n, link(s)) for n, _, s in picks]
elif day.weekday() == 0:
    message = "🎬 КИНОГИД | CINEVO\n\nНе знаете, что выбрать? Откройте каталог и воспользуйтесь фильтрами по жанрам или случайным выбором фильма. Полные открытые фильмы находятся в отдельной подборке."
    keyboard = [button("Открытые фильмы", base + "/#film-collections")]
elif day.weekday() == 6:
    method = "sendPoll"
    message = ""
    keyboard = []
else:
    name, description, slug = films[day.toordinal() % len(films)]
    message = f"🍿 ФИЛЬМ ДНЯ | CINEVO\n\n🎬 {name}\n{description}\n\nБесплатное открытое кино. Приятного просмотра! 💜"
    keyboard = [button("▶ Смотреть фильм", link(slug))]
keyboard.append(button("🍿 Весь кинотеатр", base + "/?utm_source=telegram&utm_medium=social&utm_campaign=daily"))
data = {"chat_id": "@cinevo_online", "text": message, "reply_markup": {"inline_keyboard": keyboard}}
if method == "sendPoll":
    data = {"chat_id": "@cinevo_online", "question": "🍿 Какой жанр хотите видеть чаще в CINEVO?", "options": [{"text": x} for x in ["Фантастика", "Фэнтези", "Комедия", "Анимация"]], "is_anonymous": True, "reply_markup": {"inline_keyboard": keyboard}}
payload = json.dumps(data).encode()
request = urllib.request.Request(f"https://api.telegram.org/bot{token}/{method}", data=payload, headers={"Content-Type": "application/json"})
try:
    with urllib.request.urlopen(request, timeout=30) as response:
        if not json.load(response).get("ok"):
            raise SystemExit("Telegram rejected the message.")
except Exception:
    raise SystemExit("Telegram request failed. Check bot token and channel posting permission.") from None
print("Film post published.")
