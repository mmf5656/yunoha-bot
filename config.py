# config.py
from typing import Final
import os
from dotenv import load_dotenv

load_dotenv()  # .env 読込

# ゆのはちゃん基本情報
PROJECT_NAME: Final[str] = "yunoha-bot"
BOT_NAME: Final[str] = "ゆのは"
# キャッシュ上限（.env MAX_CACHE_SIZE を優先）
MAX_CACHE_SIZE: Final[int] = int(os.getenv("MAX_CACHE_SIZE", "2000000000"))

# ファイルパス系
DATA_FILE: Final[str] = "storage/yunoha_data.json"
LOG_PREFIX: Final[str]   = "yunoha_"
LOG_DIR: Final[str]   = "storage/log/"
VOICE_DIR: Final[str] = "storage/voices"

OPENAI_MODEL: Final[str] = "gpt-4.1-mini"

DISCORD_TOKEN: Final[str] = os.getenv("DISCORD_TOKEN")
OPENAI_API_KEY: Final[str] = os.getenv("OPENAI_API_KEY")
OPENAI_ASSISTANT_ID: Final[str] = os.getenv("OPENAI_ASSISTANT_ID")

VOICEVOX_HOST: Final[str] = os.getenv("VOICEVOX_HOST", "http://127.0.0.1:50021")
BOT_PREFIX: Final[str] = os.getenv("BOT_PREFIX", "yunoha_")

# デフォルト話者
DEFAULT_SPEAKER_ID: Final[int] = int(os.getenv("DEFAULT_SPEAKER_ID", "1"))

# 読み上げ対象の最大文字数
DEFAULT_READ_MAX_CHARS: Final[int] = int(os.getenv("READ_MAX_CHARS", "100"))
