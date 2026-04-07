import time
import os
import asyncio
import yt_dlp

from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, ContextTypes, filters

TOKEN = os.getenv("BOT_TOKEN")

async def progress_hook(d):
    if d['status'] == 'downloading':
        percent = d.get('_percent_str', '').strip()
        eta = d.get('eta', 'unknown')
        speed = d.get('_speed_str', '0 KiB/s')
        msg_data = d.get('message')

        if msg_data:
            now = time.time()
            if now - msg_data['last_update'] > 2:
                text = f"Downloading... {percent}\nSpeed: {speed}\nETA: {eta}s"
                try:
                    asyncio.create_task(msg_data['telegram_msg'].edit_text(text))
                except Exception:
                    pass
                msg_data['last_update'] = now

def sync_download(url, progress_message):
    def hook_wrapper(d):
        d['message'] = {
            'telegram_msg': progress_message,
            'last_update': time.time()
        }
        asyncio.create_task(progress_hook(d))

    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': '%(title)s.%(ext)s',
        'quiet': True,
        'progress_hooks': [hook_wrapper],
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }],
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filename = ydl.prepare_filename(info)
        title = info.get('title', 'Unknown Title')

        # Normalize to mp3
        filename = filename.rsplit(".", 1)[0] + ".mp3"

        return filename, title

async def download_audio(url, progress_message):
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, sync_download, url, progress_message)



async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()

    progress_message = await update.message.reply_text(
        "[+] Downloading audio, please wait... 🎧"
    )

    try:
        audio_file, title = await download_audio(url, progress_message)

        with open(audio_file, 'rb') as f:
            await update.message.reply_audio(audio=f, title=title)
        try:
            os.remove(audio_file)
            print(f"[+] Deleted file: {audio_file}")
        except Exception as e:
            print(f"[!] Failed to delete file: {e}")

        await progress_message.edit_text("[+] Download complete ✅")

    except Exception as e:
        await progress_message.edit_text(f"[!] Failed: {e}")


# -------------------- MAIN --------------------
def main():
    if not TOKEN:
        raise ValueError("BOT_TOKEN environment variable not set!")

    print("[+] Bot is running...")

    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message)
    )

    app.run_polling()


if __name__ == '__main__':
    main()
