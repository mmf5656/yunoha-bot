import os
import json

# WIP: JSON 入出力ユーティリティ
def load_json(path: str) ->dict:
    """JSON を読み込み、辞書で返す。存在しなければ None。"""
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return None

# WIP: JSON 入出力ユーティリティ
def save_json(path: str, data: dict, backup = True):
    """JSON を保存。backup=True なら既存ファイルを .bak にコピーしてから保存。"""
    if backup and os.path.exists(path):
        with open(path, "r", encoding="utf-8") as rf:
            with open(path+".bak", "w", encoding="utf-8") as wf:
                wf.write(rf.read())
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)