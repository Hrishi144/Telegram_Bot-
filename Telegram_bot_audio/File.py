import time
from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler ,ContextTypes ,filters
import os
import yt_dlp
import asyncio

TOKEN="8202119570:AAEm47vo5k5qdPn12Gpb6HA1-FewruuPNUI"

async def progress_hook(d):
    if d['status'] == 'downloading' :
        percent =d.get('percent_str','').strip()
        etr =d.get('eta', 'unknown')
        speed =d.get('_speed_str', '0 kib/s')
        msg = d.get('message')
        if msg and (time.time() - msg['last_update'] > 2):
            text =f"Downloading...{percent}\n speed: {speed}\n ETA: {etr}s"
            asyncio.create_task(msg['telegram_msg'].edit_text(text))
            msg['last_update'] =time.time()
async def download_audio(url,progress_message):
    def hook_wrapper(d):
        d['message'] = {
            'telegram_msg' : progress_message,
            'last_update' :time.time()
        }
        asyncio.create_task(progress_hook(d))
    ydl_opts ={
        'format' : 'bestaudio/best',
        'postprocessors' : [{
            'key' :'FFmpegExtractAudio',
            'preferredcodec' : 'mp3',
            'preferredquality' : '192',
        }],
        'outtmpl' :'%(title)s.%(ext)s',
        'quiet' :True,
        'progress_hooks' : [hook_wrapper] ,
          }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url,download=True)
        filename = ydl.prepare_filename(info)
        title = info.get('title','Unknown Title')
        return filename.replace('.webm','.mp3').replace('.m4a','.mp3'), title
    

async def handle_message(update: Update, context :ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()
    progress_message = await update.message.reply_text("[+]Downloading audio, please wait.... 🎧")
    try:
        audio_file,title =await download_audio(url,progress_message)
        with open(audio_file,'rb') as f:
            await update.message.reply_audio(audio = f)
        try:
             os.remove(audio_file) 
             print(f"Deleted file:{audio_file}")
        except Exception as e:
            print(f"Failed to remove file {e}")
    except Exception as e:
        await update.message.reply_text(f"[+]Failed to download audio.ERROR:{e}")


def main():
    print("Bot is running....send a youtube link to get audio file")
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.run_polling()

if __name__ == '__main__':
    main()
