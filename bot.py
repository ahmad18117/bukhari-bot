import os
import requests
import telebot
from deep_translator import GoogleTranslator

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
if not TOKEN:
    raise RuntimeError("TELEGRAM_BOT_TOKEN environment variable is not set")

bot = telebot.TeleBot(TOKEN)
translator = GoogleTranslator(source="ar", target="ckb")

BASE_URL = "https://cdn.jsdelivr.net/gh/fawazahmed0/hadith-api@1/editions/ara-bukhari/{num}.json"

@bot.message_handler(commands=["start", "help"])
def welcome(message):
    text = (
        "بەخێربێیت بۆ بۆتی صحیح البخاری 📖\n\n"
        "تەنها ژمارەی فەرموودەیەک بنووسە (بۆ نموونە: 1) "
        "تا دەقی عەرەبی و وەرگێڕانی کوردییەکەت بۆ بنێرم.\n\n"
        "⚠️ تێبینی: وەرگێڕانە کوردییەکە ئۆتۆماتیکییە، بۆ دڵنیابوون لە مانای شەرعی و شەرح سەیری سەرچاوەی باوەڕپێکراو بکە."
    )
    bot.reply_to(message, text)

@bot.message_handler(func=lambda message: True)
def get_hadith(message):
    user_text = message.text.strip()
    if not user_text.isdigit():
        bot.reply_to(message, "تکایە تەنها ژمارە بنووسە (بۆ نموونە: 1 یان 50).")
        return

    num = int(user_text)
    if num < 1 or num > 7563:
        bot.reply_to(message, "تکایە ژمارەیەک لە نێوان 1 بۆ 7563 بنووسە.")
        return

    wait_msg = bot.reply_to(message, "⏳ کەمێک چاوەڕێ بە...")

    try:
        resp = requests.get(BASE_URL.format(num=num), timeout=10)
        if resp.status_code != 200:
            bot.edit_message_text("❌ ئەو فەرموودەیە نەدۆزرایەوە.", message.chat.id, wait_msg.message_id)
            return

        data = resp.json()
        hadiths = data.get("hadiths", [])
        if not hadiths:
            bot.edit_message_text("❌ داتای فەرموودەکە بەتاڵە.", message.chat.id, wait_msg.message_id)
            return

        arabic_text = hadiths[0].get("text", "").strip()
        if not arabic_text:
            bot.edit_message_text("❌ دەقی عەرەبی نەدۆزرایەوە.", message.chat.id, wait_msg.message_id)
            return

        kurdish_text = translator.translate(arabic_text)

        reply = (
            f"📖 صحیح البخاری — فەرموودەی ژمارە ({num})\n"
            f"┄─»🔹«─┄\n\n"
            f"🌿 {arabic_text}\n\n"
            f"┄─»🔸 وەرگێڕانی کوردی 🔸«─┄\n\n"
            f"💬 {kurdish_text}\n\n"
            f"⚠️ وەرگێڕانی ئۆتۆماتیکییە."
        )

        # ئەگەر پەیامەکە لە سنووری تێلیگرام درێژتر بوو
        if len(reply) > 4000:
            reply = reply[:4000] + "\n..."

        bot.edit_message_text(reply, message.chat.id, wait_msg.message_id)

    except Exception as e:
        bot.edit_message_text(f"❌ هەڵەیەک ڕوویدا، دووبارە هەوڵ بدەرەوە.", message.chat.id, wait_msg.message_id)

if __name__ == "__main__":
    bot.infinity_polling()

