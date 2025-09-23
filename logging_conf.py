# logging_conf.py
import logging
import os
import sys
from logging.handlers import RotatingFileHandler

def setup_logging(level: int | str = "INFO"):
    """Console + ファイル(ローテーション)へ全ロガー出力を流す初期化。discord.* も取り込む。"""
    # ログディレクトリ作成
    os.makedirs("logs", exist_ok=True)
    logfile = os.path.join("logs", "yunoha.log")

    # レベル解決
    if isinstance(level, str):
        level = getattr(logging, level.upper(), logging.INFO)

    fmt = logging.Formatter(
        fmt="%(asctime)s %(levelname)-8s %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    root = logging.getLogger()
    root.setLevel(level)

    # 重複追加を避けるためクリアしてから付け直し
    root.handlers.clear()

    # Console
    sh = logging.StreamHandler(stream=sys.stdout)
    sh.setLevel(level)
    sh.setFormatter(fmt)
    root.addHandler(sh)

    # File (rotate)
    fh = RotatingFileHandler(
        logfile,
        maxBytes=5 * 1024 * 1024,
        backupCount=20,
        encoding="utf-8",
    )
    fh.setLevel(level)
    fh.setFormatter(fmt)
    root.addHandler(fh)

    # discord の内部ロガーも親(root)へ伝播させる
    for name in (
        "discord",
        "discord.client",
        "discord.gateway",
        "discord.http",
        "discord.voice",
        "discord.voice_state",
    ):
        lg = logging.getLogger(name)
        lg.setLevel(logging.INFO)
        lg.propagate = True

    logging.getLogger(__name__).info("Logging initialized. file=%s", logfile)