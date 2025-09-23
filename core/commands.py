# core/commands.py
from client import bot
from models import cache
from models.cache import connections
from models.server_profile import yunoha_data
import config
from cogs.vc import vc


# WIP: VCで発話するコマンド
#@bot.command()
async def はなす(ctx, *args):
    """VCで発話するコマンド"""
    conn = connections.get(ctx.guild.id)
    
    await vc.talk(conn["vc"], conn["speaker_id"], args)