import os
import re
import requests
import telebot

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

def strip_tashkeel(text: str) -> str:
    return re.sub(r"[\u064B-\u065F\u0670]", "", text)

def fetch_hadith(urls: list[str], num: int) -> str | None:
    for url_tmpl in urls:
        try:
            r = requests.get(url_tmpl.format(num=num), timeout=12)
            if r.status_code == 200:
                hadiths = r.json().get("hadiths") or []
                if hadiths and isinstance(hadiths, list):
                    text = hadiths[0].get("text")
                    if text:
                        return text.strip()
        except Exception as e:
            print(f"API error: {e}")
    return None

def translate_mymemory(text: str, langpair: str) -> str | None:
    try:
        r = requests.get(
            "https://api.mymemory.translated.net/get",
            params={"q": text[:480], "langpair": langpair},
            timeout=12,
        )
        if r.status_code == 200:
            data = r.json()
            translated = (data.get("responseData") or {}).get("translatedText") or ""
            translated = translated.strip()
            if translated and "MYMEMORY WARNING" not in translated.upper():
                return translated
    except Exception as e:
        print(f"MyMemory error ({langpair}): {e}")
    return None

def translate_chunked(text: str, langpair: str) -> str | None:
    parts = [text[i:i + 450] for i in range(0, min(len(text), 2700), 450)]
    out = []
    for p in parts:
        t = translate_mymemory(p, langpair)
        if not t:
            return None
        out.append(t)
    return " ".join(out).strip()

def translate_to_kurdish(ar_text: str, num: int) -> str:
    clean_ar = strip_tashkeel(ar_text)
    ku = translate_chunked(clean_ar, "ar|ckb")
    if ku:
        return ku

    en_text = fetch_hadith(EN_API_URLS, num)
    if en_text:
        ku_en = translate_chunked(en_text, "en|ckb")
        if ku_en:
            return ku_en

    return "وەرگێڕانی ئۆتۆماتیکی کاتیانە بەردەست نەبوو."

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
        ar_text = fetch_hadith(AR_API_URLS, num)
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
