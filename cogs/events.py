import discord
from core.client import bot
from models.cache import connections
import config

@bot.event
async def on_ready():
    """起動時ログを出すだけの簡易イベント。"""
    print(f"Logged in as {bot.user} ({bot.user.id})")

@bot.event
async def on_message(message: discord.Message):
    """読み上げ対象チャンネルのメッセージを合成キューへ投入する。接頭辞は bot コマンドへ委譲。"""
    if message.content.startswith(config.BOT_PREFIX):
        await bot.process_commands(message)
        return

    if message.author.bot or not message.guild:
        return

    conn = connections.get(message.guild.id)
    if not conn or message.channel.id != conn["text_channel"].id:
        return

    await conn["synth_queue"].put(message.content)
