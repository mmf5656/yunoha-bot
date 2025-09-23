from discord.ext import commands
from client import bot
from models.cache import connections
import config

bot: commands.Bot | None = None

aSYNC = False

# 起動時に実行されるイベント
@bot.event
async def on_ready():
    """起動時にログを出すだけの簡易イベント。"""
    print(f"Logged in as {bot.user} ({bot.user.id})")

# 離脱を検知
@bot.event
async def on_voice_state_update(member, before, after):
    """Bot 自身が VC を離脱したら guild の接続情報を掃除する。"""
    # ゆのはちゃん自身が VC を離れたかどうかチェック
    if not member.bot:
        return

    if before.channel and not after.channel:
        # 離脱を検知！辞書から削除
        guild_id = member.guild.id
        if guild_id in connections:
            del connections[guild_id]
            print(f"[INFO] {member.name} が切断されたので接続情報を削除したよ")

@bot.event
async def on_message(message):
    """読み上げ対象のメッセージだけを処理し、キューへ投入する。"""
    # prefix は既存コマンドへ
    if message.content.startswith(config.BOT_PREFIX):
        await bot.process_commands(message)
        return
    # bot/DM は無視
    if message.author.bot or not message.guild:
        return

    conn = connections.get(message.guild.id)
    if not conn:
        return
    if message.channel.id != conn["text_channel"].id:
        return

    # 読み上げはキュー投入だけにする（再生は player_loop）
    await conn["queue"].put(message.content)