# cogs/vc.py
import io
import re
import asyncio
import discord
from discord import app_commands
from core.client import bot
from models import cache
from models.cache import connections
from models.server_profile import yunoha_data
from services import voicevox_client
import config

# 通話チャンネルに参加するコマンド
@bot.tree.command(name='yunoha_join', description='通話チャンネルに入るよ') 
@app_commands.describe(vc_channel="入るボイスチャンネルだよ")
async def join_voicechannel(interaction: discord.Interaction, vc_channel: discord.VoiceChannel):
    """VCに接続し、読み上げ対象テキストチャンネルと合成/再生キューを準備する。"""
    await interaction.response.defer()
    sender_tc = interaction.channel
    vcon = await vc_channel.connect()

    yunoha_data["servers"]
    connections[interaction.guild.id] = cache.make_connection(
        config.DEFAULT_SPEAKER_ID,
        vcon,
        sender_tc,
    )
    conn = connections[interaction.guild.id]
    conn["read_max_chars"] = config.DEFAULT_READ_MAX_CHARS

    # タスク起動（合成→再生）
    conn["synth_task"] = asyncio.create_task(synth_loop(interaction.guild.id))
    conn["player_task"] = asyncio.create_task(player_loop(interaction.guild.id))

    await interaction.followup.send(f"{vc_channel.name} におじゃまして、{sender_tc.name}をみるよ！")

# 通話チャンネルから抜けるコマンド
@bot.tree.command(name='yunoha_disconnect', description='通話チャンネルから出ていくよ') 
async def disconnect_voicechannel(interaction: discord.Interaction):
    """VCから切断し、合成/再生タスクを停止して接続情報を片付ける。"""
    await interaction.response.defer()
    conn = connections.get(interaction.guild.id)
    if not conn or not conn.get("vc"):
        await interaction.followup.send("ボイスチャンネルにいないよ～", ephemeral=True)
        return

    # タスク停止（合成→再生の順で停止）
    for tname in ("synth_task", "player_task"):
        task = conn.get(tname)
        if task and not task.done():
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
            conn[tname] = None

    await conn["vc"].disconnect()
    del connections[interaction.guild.id]
    await interaction.followup.send("ボイスチャンネルから抜けるよ。またね～っ！✨")

# 設定関連はそのまま
@bot.tree.command(name='yunoha_settings_set_readmax', description='読み上げの最大文字数を設定するよ')
@app_commands.describe(read_max_chars="100")
async def settings_set_readmax(interaction: discord.Interaction, read_max_chars: int):
    """このサーバー(guild)セッションの読み上げ最大文字数を変更する。"""
    await interaction.response.defer(thinking=False, ephemeral=True)
    conn = connections.get(interaction.guild.id)
    if not conn:
        await interaction.followup.send("まず /yunoha_join で接続してね", ephemeral=True)
        return
    if read_max_chars > 400:
        await interaction.followup.send("400文字以下にしてね", ephemeral=True)
        return
    conn["read_max_chars"] = read_max_chars
    await interaction.followup.send(f"読み上げ最大文字数を {read_max_chars} に設定したよ", ephemeral=True)


@bot.tree.command(name='yunoha_clearqueue', description='読み上げキューをクリアするよ')
@app_commands.describe(stop_current="いま再生中も止める？")
async def clear_queue(interaction: discord.Interaction, stop_current: bool = False):
    """キュー内の未再生テキストを消去し、必要に応じて現在の再生も停止する。"""
    await interaction.response.defer(thinking=False, ephemeral=True)
    conn = connections.get(interaction.guild.id)
    if not conn:
        await interaction.followup.send("接続していないよ", ephemeral=True)
        return
    cleared = 0
    # 合成キューと再生キュー両方をクリア
    for qname in ("synth_queue", "play_queue"):
        q: asyncio.Queue = conn[qname]
        try:
            while not q.empty():
                q.get_nowait()
                q.task_done()
                cleared += 1
        except asyncio.QueueEmpty:
            pass
    if stop_current and conn["vc"].is_playing():
        conn["vc"].stop()
    await interaction.followup.send(f"キューを {cleared} 件クリアしたよ{'（再生も停止したよ）' if stop_current else ''}", ephemeral=True)

# 整形ロジック
_url_pat = re.compile(r"https?://\S+", re.IGNORECASE)
_custom_emoji_pat = re.compile(r"<a?:[^:>]+:\d+>")

def _preprocess_text(text: str, max_chars: int) -> str:
    """URLとカスタム絵文字を省略表記に置換し、最大長に収めて返す。"""
    text = _url_pat.sub(" URL省略 ", text)
    text = _custom_emoji_pat.sub(" 絵文字省略 ", text)
    text = re.sub(r"\s{2,}", " ", text).strip()
    if len(text) > max_chars:
        text = text[:max_chars] + " 以下省略"
    return text

# 合成ループ（テキスト→WAV生成 or キャッシュ）
async def synth_loop(guild_id: int):
    """合成キューからテキストを取り出して WAV を生成し、再生キューへ投入するループ。"""
    conn = connections[guild_id]
    while True:
        text = await conn["synth_queue"].get()
        sanitized = _preprocess_text(text, conn.get("read_max_chars", config.DEFAULT_READ_MAX_CHARS))
        if not sanitized:
            conn["synth_queue"].task_done()
            continue
        path = cache.get_cached_path_by_text(sanitized)
        if not path:
            # 生成してキャッシュへ
            path = await voicevox_client.make_wav(sanitized, conn["speaker_id"])
        else:
            cache.touch_cache_entry(sanitized)
        # 再生キューへ投入
        await conn["play_queue"].put(path)
        conn["synth_queue"].task_done()

# 再生ループ（WAVパス→VC再生）
async def player_loop(guild_id: int):
    """再生キューから WAV パスを取り出して VC で再生するループ。"""
    conn = connections[guild_id]
    vc = conn["vc"]
    while True:
        path = await conn["play_queue"].get()
        await play_wav(vc, path)
        # 再生完了まで待機
        while vc.is_playing():
            await asyncio.sleep(0.5)
        conn["play_queue"].task_done()

# VC で WAV を再生
async def play_wav(vc, file="yunoha_test.wav"):
    """ローカルの WAV ファイルを FFmpegPCMAudio で VC に再生する。"""
    audio_source = discord.FFmpegPCMAudio(file)
    vc.play(audio_source)