# server_profile.py
import json, os
from collections import defaultdict
from dataclasses import dataclass, field

import config
import utils.json_io as json_io

@dataclass
class yunoha:
    globalsettings: dict
    servers: dict
    users: dict
    version: str
@dataclass
class connections:
    globalsettings: dict
    servers: dict
    users: dict
    version: str


# WIP: デフォルトの永続空データ構造
def _blank_tree():
    """デフォルトの空データ構造を返す。"""
    return {
        "global": {"language": "ja", "default_voice": 1},
        "servers": {},        # guild_id → {...}
        "users": {},          # user_id  → {...}
        "version": "0.1"
    }

def load_yunoha_data() -> dict:
    """json からデータを読み込み、辞書で返す。存在しなければ空データを返す。"""
    ret = json_io.load_json(config.DATA_FILE)
    if not ret:
        return _blank_tree()

def save_yunoha_data(data: dict):
    """データを json に保存（原子置換）。"""
    json_io.save_json(data, config.DATA_FILE)

yunoha_data = load_yunoha_data()

temp_server       : defaultdict = defaultdict(dict)
temp_server_user  : defaultdict = defaultdict(lambda: defaultdict(dict))

connections : None