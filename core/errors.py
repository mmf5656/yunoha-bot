# core/errors.py
from typing import Optional
from discord.ext import commands

class YunohaError(commands.CommandError):
    """ゆのはボット内で発生するエラーの基底クラス。"""
    def __init__(self, message: str, inner_error: Optional[Exception] = None):
        super().__init__(message)
        self.inner_error = inner_error