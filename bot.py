import os, re, html, requests, telebot

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
bot = telebot.TeleBot(TOKEN)

AR_URLS = [
    "https://cdn.jsdelivr.net/gh/fawazahmed0/hadith-api@1/editions/ara-bukhari/{num}.min.json",
    "https://raw.githubusercontent.com/fawazahmed0/hadith-api/1/editions/ara-bukhari/{num}.min.json",
]

def strip_tashkeel(text: str) -> str:
    return re.sub(r"[\u064B-\u065F\u0670]", "", text)

def fetch_ar(num: int) -> str | None:
    for tmpl in AR_URLS:
        try:
            r = requests.get(tmpl.format(num=num), timeout=12)
            if r.status_code == 200:
                hadiths = r.json().get("hadiths") or []
                if hadiths and hadiths[0].get("text"):
                    return hadiths[0]["text"].strip()
        except Exception as e:
            print("AR fetch error:", e)
    return None

def mm_part(chunk: str) -> str | None:
    try:
        r = requests.get(
            "https://api.mymemory.translated.net/get",
            params={"q": chunk, "langpair": "ar|ckb"},
            timeout=12,
        )
        if r.status_code != 200:
            return None
        data = r.json()
        txt = ((data.get("responseData") or {}).get("translatedText") or "").strip()
        txt = html.unescape(txt)
        if not txt or "MYMEMORY WARNING" in txt.upper():
            return None
        return txt
    except Exception as e:
        print("MM error:", e)
        return None

def translate_ar_to_ckb(ar_text: str) -> str:
    clean = re.sub(r"\s+", " ", strip_tashkeel(ar_text)).strip()
    sentences = re.split(r"(?<=[.،؛:؟!])\s+", clean)
    chunks, cur = [], ""
    for s in sentences:
        if len(cur) + len(s) + 1 <= 380:
            cur = f"{cur} {s}".strip()
        else:
            if cur:
                chunks.append(cur)
            cur = s[:380]
    if cur:
        chunks.append(cur)

    out = []
    for ch in chunks[:10]:
        t = mm_part(ch)
        out.append(t if t else f"[{ch}]")
    return " ".join(out).strip()

def send_long(chat_id: int, text: str):
    for i in range(0, len(text), 3800):
        bot.send_message(chat_id, text[i:i + 3800])

@bot.message_handler(commands=["start"])
def start(m):
    bot.reply_to(
        m,
        "بەخێربێیت بۆ بۆتی صحیح البخاری!\n"
        "ژمارەی فەرموودەیەک بنێرە (بۆ نموونە: 5).\n"
        "⚙️ گەشەپێدراو لەلایەن: @ahma_dd0 — بۆ هەر کێشەیەک پەیوەندی بکە."
    )

@bot.message_handler(func=lambda m: True)
def handle(m):
    raw = (m.text or "").strip()
    if not raw.isdigit():
        bot.reply_to(m, "تەنها ژمارە بنێرە.")
        return
    num = int(raw)
    bot.send_chat_action(m.chat.id, "typing")

    ar = fetch_ar(num)
    if not ar:
        bot.reply_to(m, f"فەرموودەی {num} نەدۆزرایەوە.")
        return

    ku = translate_ar_to_ckb(ar)
    msg = (
        f"📖 صحیح البخاری — فەرموودەی {num}\n\n"
        f"🇸🇦 عەرەبی:\n{ar}\n\n"
        f"کوردی:\n{ku}\n\n"
        f"📚 بۆ دڵنیابوونەوە لە شەرح و وردەکاریی زیاتر، سەیری سەرچاوە باوەڕپێکراوەکانی فەرموودە بکە.\n"
        f"⚙️ گەشەپێدراو لەلایەن: @ahma_dd0 — بۆ هەر کێشەیەک پەیوەندی بکە."
    )
    send_long(m.chat.id, msg)

print("Bot running...")
bot.infinity_polling(skip_pending=True, timeout=20, long_polling_timeout=20)
