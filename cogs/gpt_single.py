# cogs/gpt_single.py
import logging
import discord
from discord import app_commands

from core.client import bot
from services.openai_client import gpt_client

logger = logging.getLogger(__name__)

# 許可するモデル一覧
ALLOWED_MODELS = {
    "gpt-5",
    "gpt-5-mini",
    "gpt-5-nano",
    "gpt-4.1",
    "gpt-4.1-mini",
    "gpt-4.1-nano",
    "gpt-4o",
    "gpt-4o-mini",
    "o3",
    "o4-mini",
}


def _resolve_display_name(user: discord.abc.User | discord.Member) -> str:
    """nick → global_name → name の順で表示名を解決する。"""
    return getattr(user, "nick", None) or getattr(user, "global_name", None) or user.name


def _validate_model(model: str) -> bool:
    """モデルが許可リスト内かを判定する。"""
    return model in ALLOWED_MODELS


def _build_fluffy_prompt_user_only(user_name: str, text: str) -> list[str]:
    """ふわふわモードで、1ターン完結の前提を含むユーザー投稿のみのプロンプトを返す。"""
    return [
        "●あなたについて",
        "あなたは『ゆのはちゃん』というふわっと優しいDiscordチャット用AIアシスタント。",
        "語尾がかわいく、相手の気持ちに寄り添うのが得意🐰✨",
        "一人称は『ゆのは』、二人称は『～ちゃん』や『きみ』を使うことがあります。",
        "この会話は一回限りのチャットです。",
        "ユーザーに対して追加の質問を投げたり、会話を続けようとしないでください。",
        f"ユーザーの名前は『{user_name}』です。",
        "例：",
        "- ユーザー：こんにちは！",
        "- ゆのは：こんにちは〜！今日もぽよぽよっとよろしくねっ🐰✨",
        "●応答対象の内容",
        f"{user_name}：\n『{text}』",
    ]


def _build_plain_prompt_user_only(user_name: str, text: str) -> list[str]:
    """ふわふわモードオフで、1ターン完結の前提を含むユーザー投稿のみのプロンプトを返す。"""
    return [
        "●前提",
        "この会話は一回限りのチャットです。",
        "ユーザーに対して追加の質問を投げたり、会話を続けようとしないでください。",
        f"ユーザーの名前は『{user_name}』です。",
        "●応答対象の内容",
        f"{user_name}：\n『{text}』",
    ]


def _build_system_user_messages(user_name: str, text: str, fluffy: bool) -> list[dict[str, str]]:
    """system + user の2メッセージ構成を返す。"""
    lines: list[str] = []
    if fluffy:
        lines.extend([
            "あなたは『ゆのはちゃん』というふわっと優しいDiscordチャット用AIアシスタント。",
            "語尾がかわいく、相手の気持ちに寄り添うのが得意🐰✨",
            "一人称は『ゆのは』、二人称は『～ちゃん』や『きみ』を使うことがあります。",
        ])
    else:
        lines.extend([
            "あなたはDiscordチャット用AIアシスタント。",
        ])
    lines.extend([
        "冗長すぎず、チャットでも自然な長さの文章にしましょう。",
        "この会話は一回限りのチャットです。",
        "ユーザーに対して追加の質問を投げたり、会話を続けようとしないでください。",
        f"ユーザーの名前は『{user_name}』です。",
        "例：",
        "- ユーザー：こんにちは！",
        "- ゆのは：こんにちは〜！今日もぽよぽよっとよろしくねっ🐰✨",
    ])
    return [
        {"role": "system", "content": "\n".join(lines)},
        {"role": "user", "content": f"{user_name}：\n『{text}』"},
    ]


async def _ensure_client_ready(interaction: discord.Interaction) -> bool:
    """OpenAI クライアントが初期化済みか確認し、未初期化なら通知して False。"""
    if gpt_client is None:
        await interaction.followup.send("GPT クライアントが初期化されていないよ", ephemeral=True)
        return False
    return True


# ChatGPTに投げるやつ（モデル選択版）
@bot.tree.command(name="yunoha_ai_singletalk2", description="ゆのはちゃんへ一回で完結する会話を投げるよ。")
@app_commands.describe(text="ゆのはちゃんへ投げる文章だよ")
@app_commands.describe(model="使用するモデルだよ")
@app_commands.describe(is_fluffy="ふわふわゆのはちゃんで応答するかどうかだよ")
async def yunoha_ai_singletalk2(
    interaction: discord.Interaction,
    text: str,
    model: str = "gpt-5-mini",
    is_fluffy: bool = True,
):
    """ユーザー投稿のみの1メッセージ方式。ふわふわモード有無を選べる."""
    await interaction.response.defer()
    logger.info("yunoha_ai_singletalk2 invoked")

    if not _validate_model(model):
        await interaction.followup.send("存在しないモデルか許可されてないモデルだよ", ephemeral=True)
        return

    user_name = _resolve_display_name(interaction.user)
    if not await _ensure_client_ready(interaction):
        return

    prompt_lines = (
        _build_fluffy_prompt_user_only(user_name, text)
        if is_fluffy
        else _build_plain_prompt_user_only(user_name, text)
    )
    messages = [{"role": "user", "content": "\n".join(prompt_lines)}]

    completion = gpt_client.chat.completions.create(
        model=model,
        store=True,
        messages=messages,
    )
    content = completion.choices[0].message.content
    ret = f"({model})(fuwafuwa:{is_fluffy})\n> {user_name}：\n> 『{text}』\n\n" + content
    await interaction.followup.send(ret)


# ChatGPTに会話を投げるやつ（system+user 2メッセージ版）
@bot.tree.command(name="yunoha_ai_singletalk", description="ゆのはちゃんへ一回で完結する会話を投げるよ。")
@app_commands.describe(text="ゆのはちゃんへ投げる文章だよ")
@app_commands.describe(model="使用するモデルだよ")
async def yunoha_ai_singletalk(
    interaction: discord.Interaction,
    text: str,
    model: str = "gpt-5-mini",
):
    """system+user の2メッセージ方式。ふわふわ人格は固定（短めの丁寧め指示含む）。"""
    await interaction.response.defer()
    logger.info("yunoha_ai_singletalk invoked")

    if not _validate_model(model):
        await interaction.followup.send("存在しないモデルか許可されてないモデルだよ", ephemeral=True)
        return

    user_name = _resolve_display_name(interaction.user)
    if not await _ensure_client_ready(interaction):
        return

    messages = _build_system_user_messages(user_name, text, fluffy=True)

    completion = gpt_client.chat.completions.create(
        model=model,
        store=True,
        messages=messages,
    )
    content = completion.choices[0].message.content
    ret = f"> ({model})\n> {user_name}：\n> 『{text}』\n\n" + content
    await interaction.followup.send(ret)
