# cogs/voicevox.py
import discord
from discord import app_commands
from discord import File
from core.client import bot

from models.cache import connections
from models.server_profile import yunoha_data

from services.voicevox_client import voicevox_client


# 話者を変更するやつ
@bot.tree.command(name='yunoha_settings_setspeaker', description='話者を変更するよ') 
@app_commands.describe(speaker_id="話者ID")
async def settings_SetSpeaker(interaction: discord.Interaction, speaker_id: int):
    """話者を変更する。"""
    conn = connections.get(interaction.guild.id);
    conn["speaker_id"] = speaker_id
    interaction.followup.send(f"話者をid:{speaker_id}に変更したよ。", ephemeral=True)
    
# 読み上げファイルをつくるやつ
#@bot.tree.command(name='yunoha_voicevox_make', description='文章を読み上げた音声ファイルを作るよ') 
@app_commands.describe(text="読み上げる文章")
async def settings_SetSpeaker(interaction: discord.Interaction, text: str, speaker_id:int=1):
    """文章を読み上げた音声ファイルを作る"""
    rp = await interaction.response.defer()
    path = voicevox_client.make_wav(text, speaker_id)
    msg = f"> {text}\nこれを読み上げたファイルだよー"
    interaction.followup.send(msg, file=File(path))