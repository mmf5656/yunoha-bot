# core/client.py
import asyncio
import logging
import discord
from discord.ext import commands

import config
import logging_conf
from services import openai_client
from models.cache import connections


bot: commands.Bot | None = None
logger = logging.getLogger(__name__)


def create_bot() -> commands.Bot:
    """Bot インスタンスを作成し、on_ready イベントを登録して返す。"""
    intents = discord.Intents.all()
    b = commands.Bot(command_prefix=config.BOT_PREFIX, intents=intents)

    @b.event
    async def on_ready():
        try:
            synced = await b.tree.sync()
            logger.info("Synced %d app commands.", len(synced))
        except Exception:
            logger.exception("App command sync failed")
        logger.info("Logged in as %s (%s)", b.user, getattr(b.user, 'id', '?'))
    return b


async def _shutdown_voice():
    """全サーバー(guild)の合成/再生タスクを停止し、VC を安全に切断する。"""
    for gid, conn in list(connections.items()):
        # タスク停止
        for tname in ("synth_task", "player_task"):
            task = conn.get(tname)
            if task and not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
                except Exception:
                    logger.exception("Error while cancelling %s for guild %s", tname, gid)
                conn[tname] = None
        # VC 停止/切断
        vc = conn.get("vc")
        if vc:
            try:
                if vc.is_playing():
                    vc.stop()
                await vc.disconnect()
            except Exception:
                logger.exception("Error while disconnecting VC for guild %s", gid)
        connections.pop(gid, None)


async def start_bot():
    """Bot を起動し、SIGINT 等で終了時にクリーンアップする。"""
    # ログ
    logging_conf.setup_logging()
    logger.info("Starting bot...")
    # OpenAI 初期化
    openai_client.initialize()

    # Bot 作成
    global bot
    bot = create_bot()

    # コマンド登録（循環参照回避のため遅延 import）
    import cogs.gpt_single  # noqa: F401
    import cogs.vc          # noqa: F401
    import cogs.events      # noqa: F401

    # 起動
    if not config.DISCORD_TOKEN:
        raise RuntimeError("DISCORD_TOKEN is not set")
    try:
        await bot.start(config.DISCORD_TOKEN)
    finally:
        logger.info("Shutting down... cleaning up voice tasks")
        await _shutdown_voice()
        logger.info("Shutdown complete")