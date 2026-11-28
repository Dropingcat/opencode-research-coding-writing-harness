"""Bulk media downloader from a Telegram group via Telethon.

Requires env vars:
    TG_API_ID   - from https://my.telegram.org (API development tools)
    TG_API_HASH - from https://my.telegram.org (API development tools)
    TG_ENTITY   - username / phone / group-or-user ID to download from
                  (e.g. a group ID like -1001234567890)
    TG_OUTDIR   - output directory (default: tg_downloads)
    TG_SESSION  - telethon session name (default: tg_downloader)

Usage:
    python telegram_downloader.py
"""

import asyncio
import os

from telethon import TelegramClient
from telethon.errors import FloodWaitError

API_ID = int(os.environ.get("TG_API_ID", "0"))
API_HASH = os.environ.get("TG_API_HASH", "")
SESSION = os.environ.get("TG_SESSION", "tg_downloader")
ENTITY = os.environ.get("TG_ENTITY", "")
OUTDIR = os.environ.get("TG_OUTDIR", "tg_downloads")


async def main() -> None:
    if not API_ID or not API_HASH:
        raise SystemExit(
            "Set TG_API_ID and TG_API_HASH environment variables first. "
            "Get them at https://my.telegram.org -> API development tools."
        )
    if not ENTITY:
        raise SystemExit("Set TG_ENTITY environment variable (username, phone or chat ID).")

    async with TelegramClient(SESSION, API_ID, API_HASH) as client:
        await client.start()

        os.makedirs(OUTDIR, exist_ok=True)
        downloaded = 0
        skipped = 0
        delay = float(os.environ.get("TG_DELAY", "1"))

        async for msg in client.iter_messages(ENTITY, limit=1000000):
            if msg.media is None:
                continue
            filename = f"{msg.id}_{msg.date.strftime('%Y%m%d_%H%M%S')}"
            path = os.path.join(OUTDIR, filename)
            if os.path.exists(path):
                skipped += 1
                continue
            try:
                await client.download_media(msg, file_name=filename)
            except FloodWaitError as e:
                await asyncio.sleep(e.seconds)
            downloaded += 1
            print(f"OK {msg.id} {msg.date}", flush=True)
            await asyncio.sleep(delay)  # пауза между скачиваниями, чтобы не словить флуд-лимит

        print(f"Downloaded: {downloaded}, skipped(existing): {skipped}")


if __name__ == "__main__":
    asyncio.run(main())
