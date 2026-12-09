import os
import io
import asyncio
import logging

import requests
import replicate
from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.environ["BOT_TOKEN"]
# REPLICATE_API_TOKEN muhit o'zgaruvchisini replicate kutubxonasi o'zi o'qiydi
DEFAULT_DURATION = 15   # soniya
MAX_DURATION = 30       # soniya


def generate_music(prompt: str, duration: int) -> bytes:
    """Replicate orqali MusicGen yordamida matndan musiqa yaratadi."""
    output = replicate.run(
        "meta/musicgen",
        input={
            "prompt": prompt,
            "duration": duration,
            "output_format": "mp3",
            "normalization_strategy": "peak",
        },
    )
    if hasattr(output, "read"):
        return output.read()
    if isinstance(output, (list, tuple)):
        output = output[0]
    r = requests.get(str(output), timeout=120)
    r.raise_for_status()
    return r.content


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Salom! 🎵 Men matndan musiqa yaratib beraman.\n\n"
        "Qanday musiqa xohlasangiz, tasvirlab yozing. Masalan:\n"
        "• sokin piano musiqasi, yomg'irli kecha\n"
        "• energiyali elektron musiqa, tez ritm\n\n"
        f"Davomiylikni ko'rsatish uchun oxiriga raqam qo'shing: "
        f"`sokin gitara 20` (maksimum {MAX_DURATION} soniya).\n"
        "Ingliz tilida yozsangiz natija yaxshiroq bo'ladi.",
        parse_mode="Markdown",
    )


def parse_request(text: str):
    parts = text.strip().rsplit(" ", 1)
    duration = DEFAULT_DURATION
    prompt = text.strip()
    if len(parts) == 2 and parts[1].isdigit():
        duration = max(5, min(int(parts[1]), MAX_DURATION))
        prompt = parts[0]
    return prompt, duration


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    prompt, duration = parse_request(update.message.text)
    if len(prompt) < 3:
        await update.message.reply_text("Iltimos, musiqani biroz batafsilroq tasvirlang.")
        return

    status = await update.message.reply_text(
        f"🎶 Musiqa yaratilmoqda ({duration} soniya)... Bu 1-2 daqiqa olishi mumkin."
    )
    await context.bot.send_chat_action(update.effective_chat.id, ChatAction.UPLOAD_VOICE)

    try:
        audio_bytes = await asyncio.to_thread(generate_music, prompt, duration)
        audio = io.BytesIO(audio_bytes)
        audio.name = "musiqa.mp3"
        await update.message.reply_audio(
            audio=audio,
            title=prompt[:60],
            performer="AI Music Bot",
            caption=f"🎵 {prompt}",
        )
        await status.delete()
    except Exception:
        logger.exception("Musiqa yaratishda xatolik")
        await status.edit_text("❌ Musiqa yaratib bo'lmadi. Birozdan so'ng qayta urinib ko'ring.")


def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    logger.info("Bot ishga tushdi")
    app.run_polling()


if __name__ == "__main__":
    main()
