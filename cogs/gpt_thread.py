import datetime
import json
import asyncio
import discord
from openai import OpenAI

from models.server_profile import yunoha_data

# WIP: サーバー情報取得＋新規作成
def set_newserver_infomation(server_id: int):
    """サーバー情報を取得、なければ新規作成して返す。"""
    if server_id not in yunoha_data["servers"]:
        yunoha_data["servers"][server_id] = {
            "thread_id": None,
            "users":None
        }
    return yunoha_data["servers"][server_id]

#WIP: ユーザー情報取得＋新規作成
def set_newuser_infomation(server_id: int, user):
    """サーバー内のユーザー情報を取得、なければ新規作成して返す。"""
    if server_id not in yunoha_data["servers"]:
        set_newserver_infomation(server_id)
    sv = yunoha_data["servers"][server_id]
    if user.id not in sv.users:
        sv.users[user.id]={
            "name": user.name,
            "nickname": None,
            "created_time": datetime.datetime.now(),
            "datetime_latest": datetime.datetime.now(),
            "custom_prompt": ""
        }
    return sv.users[user.id]

# WIP: GPT Thread 会話開始
async def start_conversation(server_id: int, user, message: str, assistant_id: str):
    """ ゆのはちゃんとの会話を開始し、応答を返す。"""
    # 1. スレッドとユーザー情報の準備
    sv = set_newserver_infomation(server_id)
    if not sv.thread_id:
        thread = await OpenAI.beta.threads.acreate()
        sv["thread_id"] = thread.id
        thread_id = thread.id
    else:
        thread_id = sv["thread_id"]

    userinfo = set_newuser_infomation(server_id, user)

    # 2. メッセージ追加
    if not userinfo["nickname"]:
        name = userinfo["nickname"]
    else:
        name = userinfo["name"]
    prompt = f"以下の会話をしているのは「{name}」さんです。"+userinfo["custom_prompt"],

    await OpenAI.beta.threads.messages.create(
        thread_id=thread_id,
        role="user",
        content=prompt+"\n"+message,
    )

    # 3. Run（Assistantを実行）
    run = await OpenAI.beta.threads.runs.create(
        thread_id=thread_id,
        assistant_id=assistant_id,
    )

    # ④ 完了を待つ
    while True:
        run = await OpenAI.beta.threads.runs.retrieve(thread_id=thread_id, run_id=run.id)
        if run.status == "completed":
            break
        await asyncio.sleep(0.5)

    # ⑤ メッセージ取得
    messages = await OpenAI.beta.threads.messages.list(thread_id=thread_id)
    last_response = messages.data[0].content[0].text.value
    return last_response
