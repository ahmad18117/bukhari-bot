import os, re, requests, telebot

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
bot = telebot.TeleBot(TOKEN)

def fetch_ar(num):
    url = f"https://cdn.jsdelivr.net/gh/fawazahmed0/hadith-api@1/editions/ara-bukhari/{num}.min.json"
    r = requests.get(url, timeout=10)
    r.raise_for_status()
    return r.json()["hadiths"][0]["text"].strip()

def tr_mm(text):
    clean = re.sub(r"[\u064B-\u065F\u0670]", "", text)[:450]
    r = requests.get(
        "https://api.mymemory.translated.net/get",
        params={"q": clean, "langpair": "ar|ckb"},
        timeout=10,
    )
    return r.status_code, r.text[:250]

@bot.message_handler(func=lambda m: True)
def handle(m):
    txt = (m.text or "").strip()
    if not txt.isdigit():
        bot.reply_to(m, "ژمارە بنێرە.")
        return
    num = int(txt)
    try:
        ar = fetch_ar(num)
        code, body = tr_mm(ar)
        bot.reply_to(m, f"فەرموودەی {num}\n\n{ar}\n\n---\nMM {code}: {body}")
    except Exception as e:
        bot.reply_to(m, f"ERR: {e}")

bot.infinity_polling(skip_pending=True)
