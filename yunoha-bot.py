# yunoha-bot.py
import asyncio
from core.client import start_bot

if __name__ == "__main__":
    try:
        asyncio.run(start_bot())
    except KeyboardInterrupt:
        # Ctrl+C による正常終了。トレースバックを抑制。
        pass