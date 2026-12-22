# YouTube Downloader Bot

A Telegram bot built with Python, **aiogram**, and **yt-dlp**. Send the bot a YouTube video link, select an available resolution, and receive the video directly in Telegram.

## Features

- Accepts standard YouTube video links, Shorts, and `youtu.be` links.
- Validates submitted YouTube URLs.
- Retrieves video title, channel name, duration, view count, and thumbnail.
- Detects available video resolutions: 360p, 480p, 720p, and 1080p.
- Displays available resolutions as inline Telegram buttons.
- Downloads the selected resolution and sends the video to the user.
- Creates the `downloads` folder automatically.
- Deletes temporary video files after the upload attempt.
- Reads the Telegram bot token and optional tool paths from environment variables.

## Project Structure

```text
Youtube-Downloader-Bot/
├── main.py
├── requirements.txt
├── README.md
├── LICENSE
└── downloads/          # Created automatically
```

The `downloads` directory stores video files temporarily during download and upload. **You do not need to create this folder manually**; the bot creates it when it starts.

## Requirements

- Python 3.10 or newer
- A Telegram bot token
- FFmpeg (recommended for merging separate video and audio streams)
- Deno (may be required by yt-dlp for YouTube JavaScript challenge support)

## Installation

1. Clone this repository:

   ```bash
   git clone https://github.com/aLiNf07/Youtube-Downloader-Bot.git
   ```

2. Open the project directory:

   ```bash
   cd Youtube-Downloader-Bot
   ```

3. Install the Python dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Install FFmpeg and Deno, then make sure their executable files are available in your system `PATH`, or configure their paths using the environment variables below.

## Configuration

The bot reads its Telegram token from the `BOT_TOKEN` environment variable. **Never put your bot token directly in the source code or commit it to GitHub.**

### Windows CMD

Set the token for the current CMD window:

```cmd
set BOT_TOKEN=YOUR_TELEGRAM_BOT_TOKEN
```

If FFmpeg or Deno are not available through `PATH`, set their executable paths:

```cmd
set FFMPEG_PATH=C:\path\to\ffmpeg.exe
set DENO_PATH=C:\path\to\deno.exe
```

These commands apply only to the current CMD session. If you open a new terminal, set the variables again or configure them in Windows Environment Variables.

## Run the Bot

Start the bot:

```bash
python main.py
```

Open your bot in Telegram and send `/start`.

1. Send a YouTube video link.
2. Wait while the bot checks the video and available resolutions.
3. Select a resolution using the inline buttons.
4. The bot downloads the selected video and sends it to you.

## Notes and Limitations

- The script currently sets a maximum file size of **50 MB**. Larger files are rejected before being sent.
- Telegram upload limits may vary depending on the Bot API and hosting setup.
- Some videos may not be available because of privacy settings, regional restrictions, age restrictions, or other access limitations.
- FFmpeg is used when separate video and audio streams need to be merged.
- Deno may be needed by yt-dlp for some YouTube extraction processes.
- Use this project only with content you have permission to download. Respect copyright and the applicable platform terms.

## Support the Project

If you find this project useful, please consider supporting its development:

- ⭐ **Star this repository** on GitHub.
- 👤 **Follow my GitHub profile**: [@aLiNf07](https://github.com/aLiNf07).
- 🐛 **Report bugs** or suggest improvements through GitHub Issues.
- 📢 **Share this project** with other developers.

Every star, suggestion, and contribution is appreciated. Thank you for supporting the project!
