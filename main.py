import os
import re
import uuid
import html
import asyncio
import logging
import shutil
from pathlib import Path
from urllib.parse import urlparse, parse_qs

import yt_dlp

from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import CommandStart
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import FSInputFile
from aiogram.utils.keyboard import InlineKeyboardBuilder


TOKEN = os.getenv("BOT_TOKEN")
if not TOKEN:
    raise ValueError("BOT_TOKEN environment variable is missing.")

# Set these environment variables if FFmpeg or Deno are not in PATH.
FFMPEG_PATH = os.getenv("FFMPEG_PATH") or shutil.which("ffmpeg")
DENO_PATH = os.getenv("DENO_PATH") or shutil.which("deno")

DOWNLOAD_DIR = Path("downloads")
DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE = 50 * 1024 * 1024
ALLOWED_QUALITIES = [360, 480, 720, 1080]

bot = Bot(
    token=TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML)
)
dp = Dispatcher()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)


def valid_youtube_url(url: str) -> bool:
    try:
        url = url.strip()
        if not url.startswith(("http://", "https://")):
            url = "https://" + url

        parsed = urlparse(url)
        hostname = (parsed.hostname or "").lower()

        allowed_hosts = {
            "youtube.com",
            "www.youtube.com",
            "m.youtube.com",
            "youtu.be",
            "www.youtu.be",
        }
        if hostname not in allowed_hosts:
            return False

        if hostname in {"youtu.be", "www.youtu.be"}:
            video_id = parsed.path.strip("/").split("/")[0]
        elif parsed.path == "/watch":
            video_id = parse_qs(parsed.query).get("v", [""])[0]
        elif parsed.path.startswith(("/shorts/", "/live/", "/embed/")):
            parts = parsed.path.strip("/").split("/")
            video_id = parts[1] if len(parts) > 1 else ""
        else:
            return False

        return bool(re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id))
    except (TypeError, ValueError):
        return False


def get_ydl_options() -> dict:
    options = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "socket_timeout": 30,
        "retries": 3,
        "extractor_retries": 3,
    }

    if FFMPEG_PATH:
        options["ffmpeg_location"] = FFMPEG_PATH

    if DENO_PATH:
        options["js_runtimes"] = {
            "deno": {"path": DENO_PATH}
        }

    return options


def extract_video_info(url: str) -> dict:
    with yt_dlp.YoutubeDL(get_ydl_options()) as ydl:
        info = ydl.extract_info(url, download=False)

    if not info:
        raise RuntimeError("Could not retrieve video information.")

    available_heights = {
        fmt.get("height")
        for fmt in info.get("formats", [])
        if fmt.get("height") in ALLOWED_QUALITIES
        and fmt.get("vcodec")
        and fmt.get("vcodec") != "none"
    }

    return {
        "video_id": info.get("id"),
        "title": info.get("title", "Unknown"),
        "author": info.get("uploader", "Unknown"),
        "thumbnail": info.get("thumbnail"),
        "duration": info.get("duration") or 0,
        "views": info.get("view_count") or 0,
        "qualities": sorted(available_heights, reverse=True),
    }


def download_video(url: str, height: int):
    file_id = uuid.uuid4().hex
    output = str(DOWNLOAD_DIR / f"{file_id}.%(ext)s")

    format_selector = (
        f"bestvideo[height={height}][ext=mp4][vcodec^=avc1]"
        f"+bestaudio[ext=m4a]/"
        f"bestvideo[height={height}]+bestaudio/"
        f"best[height={height}]"
    )

    options = get_ydl_options()
    options.update({
        "format": format_selector,
        "outtmpl": output,
        "merge_output_format": "mp4",
        "continuedl": True,
        "fragment_retries": 5,
        "retries": 5,
    })

    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            info = ydl.extract_info(url, download=True)

        files = [
            file for file in DOWNLOAD_DIR.glob(f"{file_id}.*")
            if file.is_file()
            and not file.name.endswith((".part", ".ytdl"))
        ]
        if not files:
            raise FileNotFoundError("Downloaded file not found.")

        path = files[0]
        if path.stat().st_size > MAX_FILE_SIZE:
            raise RuntimeError("The video exceeds the Telegram upload size limit.")

        return str(path), info.get("title", "Unknown"), height

    except Exception:
        for file in DOWNLOAD_DIR.glob(f"{file_id}.*"):
            try:
                file.unlink()
            except OSError:
                pass
        raise


def quality_keyboard(video_id: str, qualities: list) -> types.InlineKeyboardMarkup:
    keyboard = InlineKeyboardBuilder()

    for height in qualities:
        keyboard.button(
            text=f"📥 {height}p",
            callback_data=f"dl:{video_id}:{height}"
        )

    keyboard.adjust(2)
    return keyboard.as_markup()


@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    await message.answer(
        "<b>YouTube Downloader</b>\n\n"
        "Send a YouTube video link, choose an available quality, "
        "and the bot will send you the video."
    )


@dp.message(F.text)
async def handle_youtube_link(message: types.Message):
    url = message.text.strip()

    if not valid_youtube_url(url):
        await message.answer("Please send a valid YouTube video link.")
        return

    status = await message.answer("Checking the video and available qualities...")

    try:
        info = await asyncio.to_thread(extract_video_info, url)

        if not info["video_id"]:
            raise RuntimeError("Video ID not found.")

        if not info["qualities"]:
            await status.edit_text("No supported video quality was found.")
            return

        qualities_text = ", ".join(
            f"{height}p" for height in info["qualities"]
        )

        caption = (
            f"📹 <b>{html.escape(info['title'])}</b>\n\n"
            f"👤 <b>Channel:</b> {html.escape(info['author'])}\n"
            f"⚙️ <b>Available qualities:</b> {qualities_text}\n"
            f"⏳ <b>Duration:</b> {info['duration']} seconds\n"
            f"👁 <b>Views:</b> {info['views']:,}\n\n"
            "Choose your preferred quality:"
        )

        keyboard = quality_keyboard(info["video_id"], info["qualities"])
        await status.delete()

        if info["thumbnail"]:
            await message.answer_photo(
                photo=info["thumbnail"],
                caption=caption[:1024],
                reply_markup=keyboard
            )
        else:
            await message.answer(caption, reply_markup=keyboard)

    except Exception as error:
        logging.exception("Video information error")
        await status.edit_text(
            "Could not retrieve video information:\n"
            f"<code>{html.escape(str(error)[:800])}</code>"
        )


@dp.callback_query(F.data.startswith("dl:"))
async def handle_download_callback(call: types.CallbackQuery):
    await call.answer()

    try:
        _, video_id, height_text = call.data.split(":")
        height = int(height_text)
    except (ValueError, AttributeError):
        await call.message.answer("Invalid download request.")
        return

    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
        await call.message.answer("Invalid video ID.")
        return

    if height not in ALLOWED_QUALITIES:
        await call.message.answer("Unsupported video quality.")
        return

    url = f"https://www.youtube.com/watch?v={video_id}"
    status = await call.message.answer(f"Downloading in {height}p...")
    path = None

    try:
        path, title, resolution = await asyncio.to_thread(
            download_video, url, height
        )

        await status.edit_text("Uploading video...")

        await call.message.answer_video(
            video=FSInputFile(path),
            caption=(
                f"📹 <b>{html.escape(title)}</b>\n"
                f"⚙️ Quality: <code>{resolution}p</code>\n"
                "✅ Video sent successfully."
            )
        )

        await status.edit_text("Download and upload completed.")

    except Exception as error:
        logging.exception("Video download error")
        await status.edit_text(
            "Download failed:\n"
            f"<code>{html.escape(str(error)[:800])}</code>"
        )

    finally:
        if path and os.path.exists(path):
            try:
                os.remove(path)
            except PermissionError:
                await asyncio.sleep(2)
                try:
                    if os.path.exists(path):
                        os.remove(path)
                except PermissionError:
                    logging.warning("Downloaded file is still in use: %s", path)


async def main():
    logging.info("Starting YouTube downloader bot...")
    await bot.delete_webhook(drop_pending_updates=True)

    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
