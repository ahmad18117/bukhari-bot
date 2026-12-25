import os
import requests
import telebot
from deep_translator import GoogleTranslator

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
if not TOKEN:
    raise RuntimeError("TELEGRAM_BOT_TOKEN environment variable is not set")

bot = telebot.TeleBot(TOKEN)

AR_API_URLS = [
    "https://cdn.jsdelivr.net/gh/fawazahmed0/hadith-api@1/editions/ara-bukhari/{num}.min.json",
    "https://raw.githubusercontent.com/fawazahmed0/hadith-api/1/editions/ara-bukhari/{num}.min.json",
]

EN_API_URLS = [
    "https://cdn.jsdelivr.net/gh/fawazahmed0/hadith-api@1/editions/eng-bukhari/{num}.min.json",
    "https://raw.githubusercontent.com/fawazahmed0/hadith-api/1/editions/eng-bukhari/{num}.min.json",
]

def fetch_hadith_ar(num: int) -> str | None:
    for url_tmpl in AR_API_URLS:
        try:
            r = requests.get(url_tmpl.format(num=num), timeout=12)
            if r.status_code != 200:
                continue
            hadiths = (r.json().get("hadiths") or [])
            if hadiths and isinstance(hadiths, list):
                text = hadiths[0].get("text")
                if text:
                    return text.strip()
        except Exception as e:
            print(f"AR API error ({url_tmpl}): {e}")
    return None

def fetch_hadith_en(num: int) -> str | None:
    for url_tmpl in EN_API_URLS:
        try:
            r = requests.get(url_tmpl.format(num=num), timeout=12)
            if r.status_code == 200:
                hadiths = (r.json().get("hadiths") or [])
                if hadiths and isinstance(hadiths, list):
                    text = hadiths[0].get("text")
                    if text:
                        return text.strip()
        except Exception as e:
            print(f"EN API error ({url_tmpl}): {e}")
    return None

def translate_to_kurdish(ar_text: str, num: int) -> str:
    for src, txt in [("ar", ar_text), ("auto", ar_text)]:
        try:
            res = GoogleTranslator(source=src, target="ckb").translate(txt[:3500])
            if res and res.strip():
                return res.strip()
        except Exception as e:
            print(f"GT ({src}->ckb) error: {e}")

    en_text = fetch_hadith_en(num)
    if en_text:
        try:
            res = GoogleTranslator(source="en", target="ckb").translate(en_text[:3500])
            if res and res.strip():
                return res.strip()
        except Exception as e:
            print(f"GT (en->ckb) error: {e}")

    return "وەرگێڕانی ئۆتۆماتیکی کاتیانە بەردەست نەبوو (Railway لۆگەکە بپشکنە)."

def send_long_message(chat_id: int, text: str):
    chunk_size = 3800
    for i in range(0, len(text), chunk_size):
        bot.send_message(chat_id, text[i:i + chunk_size])

@bot.message_handler(commands=["start"])
def handle_start(message):
    bot.reply_to(
        message,
        "بەخێربێیت بۆ بۆتی صحیح البخاری!\n"
        "تەنها ژمارەی فەرموودەیەک بنووسە (بۆ نموونە: 1)."
    )

@bot.message_handler(func=lambda m: True)
def handle_hadith(message):
    raw = (message.text or "").strip()
    if not raw.isdigit():
        bot.reply_to(message, "تکایە تەنها ژمارە بنووسە (بۆ نموونە: 1 یان 50).")
        return

    num = int(raw)
    if num < 1:
        bot.reply_to(message, "ژمارەی فەرموودە دەبێت لە 1 زیاتر بێت.")
        return

    bot.send_chat_action(message.chat.id, "typing")

    try:
        ar_text = fetch_hadith_ar(num)
        if not ar_text:
            bot.reply_to(message, f"فەرموودەی ژمارە {num} نەدۆزرایەوە.")
            return

        ku_text = translate_to_kurdish(ar_text, num)
        reply = (
            f"📖 صحیح البخاری — فەرموودەی {num}\n\n"
            f"🇸🇦 عەرەبی:\n{ar_text}\n\n"
            f"کوردی:\n{ku_text}\n\n"
            f"⚠️ تێبینی: وەرگێڕانەکە ئۆتۆماتیکییە."
        )

        send_long_message(message.chat.id, reply)
    except Exception as e:
        print(f"Handler error: {e}")
        bot.reply_to(message, "❌ هەڵەیەک ڕوویدا، دووبارە هەوڵ بدەرەوە.")

print("Bot is running...")
bot.infinity_polling(skip_pending=True, timeout=20, long_polling_timeout=20)
