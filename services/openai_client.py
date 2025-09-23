# services/openai_client.py

import os
from typing import Optional
from openai import OpenAI
import config

# グローバルな OpenAI クライアント
gpt_client: Optional[OpenAI] = None

def initialize() -> OpenAI:
    """OpenAI クライアントを初期化して返す。すでに初期化済みなら既存のインスタンスを返す。"""
    global gpt_client
    if gpt_client is not None:
        return gpt_client
    api_key = config.OPENAI_API_KEY or os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set")
    gpt_client = OpenAI(api_key=api_key)
    return gpt_client