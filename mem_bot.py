import telebot
import requests
import random
import time
import os
from collections import defaultdict

# ⚠️ ТОКЕН ВСТАВЛЕНО ПРЯМО В КОД (небезпечно для публічного використання!)
TOKEN = "8592635569:AAEcVSsWJbbVTZtMeStH3H-8Ha3CW4nlroM"

bot = telebot.TeleBot(TOKEN)

# === Глобальні константи ===
MAX_ATTEMPTS = 5
MAX_SENT_MEMES = 1000  # Обмежуємо розмір сету, щоб не забивати пам’ять

# Сховище вже надісланих мемів (обмежений розмір)
SENT_MEME_URLS = set()

# Користувацькі сабредіти: {chat_id: set(subreddits)}
USER_SUBREDDITS = defaultdict(set)

# === Мапа тем ===
MEME_TOPIC_MAP = {
    "котик": "catmemes",
    "собака": "dankmemes",
    "програмування": "ProgrammerHumor",
    "аніме": "animememes",
    "ukraine": "ukraine_memes",
    "україна": "ukraine_memes",
    "minecraft": "MinecraftMemes",
    "fallout": "FalloutMemes",
    "league of legends": "LeagueOfMemes",
    "pokemon": "pokemonmemes",
    "zelda": "ZeldaMemes",
    "skyrim": "skyrimmemes",
    "tf2": "tf2",
    "world of tanks": "WorldOfTanks",
    "wot": "WorldOfTanks",
    "world of tanks blitz": "WorldOfTanksBlitz",
    "wotb": "WorldOfTanksBlitz",
    "шутери": "RANDOM_SHOOTER_POOL",
    "ігри": "RANDOM_GAMING_POOL",
    "гра": "RANDOM_GAMING_POOL",
}

SHOOTER_SUBREDDITS_POOL = [
    "tf2", "GlobalOffensive", "CODZombies", "battlefield_4",
    "Rainbow6", "Borderlands", "apexlegends"
]

GAMING_SUBREDDITS_POOL = [
    "gamingmemes", "dankmemes", "MinecraftMemes", "LeagueOfMemes",
    "skyrimmemes", "ZeldaMemes", "pokemonmemes", "DotA2",
    "WorldOfTanks", "tf2", *SHOOTER_SUBREDDITS_POOL
]

ALL_STANDARD_SUBREDDITS = list(set(
    [v for v in MEME_TOPIC_MAP.values() if v not in ["RANDOM_GAMING_POOL", "RANDOM_SHOOTER_POOL"]] +
    GAMING_SUBREDDITS_POOL + SHOOTER_SUBREDDITS_POOL
))

def get_available_subreddits(chat_id):
    return ALL_STANDARD_SUBREDDITS + list(USER_SUBREDDITS[chat_id])

def add_sent_meme(url):
    SENT_MEME_URLS.add(url)
    if len(SENT_MEME_URLS) > MAX_SENT_MEMES:
        SENT_MEME_URLS.pop()

def send_meme(chat_id, subreddits_list=None):
    available = get_available_subreddits(chat_id)

    # Вибір сабредіту
    if subreddits_list is None:
        subreddit = random.choice(available)
        bot.send_message(chat_id, f"🎲 Шукаю випадковий мем з r/{subreddit}...")

    elif isinstance(subreddits_list, str):
        if subreddits_list == "RANDOM_GAMING_POOL":
            subreddit = random.choice(GAMING_SUBREDDITS_POOL)
            bot.send_message(chat_id, f"🎮 Ігровий мем з r/{subreddit}...")
        elif subreddits_list == "RANDOM_SHOOTER_POOL":
            subreddit = random.choice(SHOOTER_SUBREDDITS_POOL)
            bot.send_message(chat_id, f"🔫 Шутер-мем з r/{subreddit}...")
        else:
            subreddit = subreddits_list
            if subreddit not in available:
                bot.send_message(chat_id, f"❌ r/{subreddit} недоступний.")
                return
    elif isinstance(subreddits_list, list):
        valid = [s for s in subreddits_list if s in available]
        if not valid:
            bot.send_message(chat_id, "❌ Жодне з вказаних джерел не знайдено.")
            return
        subreddit = random.choice(valid)
        bot.send_message(chat_id, f"🎯 Вибираю з твого пулу: r/{subreddit}...")
    else:
        bot.send_message(chat_id, "❌ Помилка обробки джерел.")
        return

    # Пошук мема
    for attempt in range(MAX_ATTEMPTS):
        try:
            url = f"https://meme-api.com/gimme/{subreddit}"
            response = requests.get(url, timeout=8)
            response.raise_for_status()
            data = response.json()

            if not data.get("url"):
                continue

            meme_url = data["url"]
            # Фільтруємо тільки статичні зображення
            if not meme_url.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')):
                continue

            if meme_url not in SENT_MEME_URLS:
                add_sent_meme(meme_url)
                bot.send_photo(chat_id, meme_url, caption=f"r/{subreddit}")
                return

        except requests.RequestException as e:
            print(f"Помилка запиту (r/{subreddit}): {e}")
            time.sleep(1)
        except Exception as e:
            print(f"Невідома помилка: {e}")

    bot.send_message(chat_id, f"😔 Не вдалося знайти новий мем з r/{subreddit} після {MAX_ATTEMPTS} спроб.")


@bot.message_handler(commands=['meme'])
def meme_cmd(message):
    chat_id = message.chat.id
    parts = message.text.split(maxsplit=1)
    query = parts[1].lower().strip() if len(parts) > 1 else ""

    if query:
        if query in MEME_TOPIC_MAP:
            send_meme(chat_id, MEME_TOPIC_MAP[query])
            return

        sources = [s.strip() for s in query.split(',') if s.strip()]
        if sources:
            send_meme(chat_id, sources)
            return

    send_meme(chat_id)


@bot.message_handler(commands=['sources'])
def sources_cmd(message):
    chat_id = message.chat.id
    parts = message.text.split(maxsplit=3)

    if len(parts) < 2:
        user_sources = ", ".join(sorted(USER_SUBREDDITS[chat_id])) or "Немає"
        bot.send_message(chat_id, (
            f"**Твої додані джерела:** {user_sources}\n\n"
            f"Команди:\n"
            f"`/sources add subreddit` — додати\n"
            f"`/sources remove subreddit` — видалити\n"
            f"`/sources list` — повний список"
        ), parse_mode="Markdown")
        return

    action = parts[1].lower()

    if action == "add" and len(parts) == 3:
        src = parts[2].strip()
        if src in ALL_STANDARD_SUBREDDITS:
            bot.send_message(chat_id, f"⚠️ r/{src} вже є стандартним.")
        elif src:
            USER_SUBREDDITS[chat_id].add(src)
            bot.send_message(chat_id, f"✅ r/{src} додано! Використовуй `/meme {src}`", parse_mode="Markdown")
        else:
            bot.send_message(chat_id, "❌ Вкажи назву сабредіту.")

    elif action == "remove" and len(parts) == 3:
        src = parts[2].strip()
        if src in USER_SUBREDDITS[chat_id]:
            USER_SUBREDDITS[chat_id].remove(src)
            bot.send_message(chat_id, f"✅ r/{src} видалено.")
        else:
            bot.send_message(chat_id, f"⚠️ r/{src} не було у твоїх джерелах.")

    elif action == "list":
        std = ", ".join(sorted(ALL_STANDARD_SUBREDDITS))
        usr = ", ".join(sorted(USER_SUBREDDITS[chat_id])) or "Немає"
        bot.send_message(chat_id, (
            "**📚 Усі доступні джерела:**\n\n"
            f"**Стандартні:**\n{std}\n\n"
            f"**Твої:**\n{usr}"
        ), parse_mode="Markdown")

    else:
        bot.send_message(chat_id, "❌ Невідома команда. Дивись `/sources`.", parse_mode="Markdown")


@bot.message_handler(commands=['start', 'help'])
def start_help(message):
    bot.send_message(message.chat.id, (
        "👋 **Привіт! Я — мем-бот**\n\n"
        "**Команди:**\n"
        "`/meme` — випадковий мем\n"
        "`/meme котик` — за темою\n"
        "`/meme dankmemes, ProgrammerHumor` — з вказаних джерел\n"
        "`/sources` — керувати джерелами\n"
    ), parse_mode="Markdown")


print("🤖 Мем-бот запущено з вставленим токеном...")
bot.polling(none_stop=True, interval=0, timeout=20)
