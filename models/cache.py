from dataclasses import dataclass, field
import os
import json
import asyncio
from datetime import datetime, timezone
from typing import Any, Dict
from config import MAX_CACHE_SIZE, VOICE_DIR

# 永続キャッシュファイル（text→entry）
VOICE_CACHE_FILE = os.path.join(VOICE_DIR, "cache.json")

# 形: text → { file, size, speaker_id, style_id, last_access }
voice_cache: Dict[str, Dict[str, Any]] = {}

# ギルド接続情報（VC 接続とキューを保持）
connections: dict = {}


def make_connection(speaker_id, vcon, tc):
    """VC 接続情報と読み上げ用の合成/再生キューを作成して返す（各タスクは呼び出し側で作成）。"""
    return {
        "speaker_id": speaker_id,
        "vc": vcon,
        "vc_channel": vcon.channel,
        "text_channel": tc,
        "synth_queue": asyncio.Queue(),
        "play_queue": asyncio.Queue(),
        "synth_task": None,
        "player_task": None,
    }


def _ensure_dirs():
    """VOICE_DIR を作成してディレクトリの存在を保証する."""
    os.makedirs(VOICE_DIR, exist_ok=True)


def load_voice_cache() -> None:
    """JSON から音声キャッシュ情報をメモリにロードする（存在しなければ空）。"""
    _ensure_dirs()
    global voice_cache
    try:
        if os.path.exists(VOICE_CACHE_FILE):
            with open(VOICE_CACHE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    voice_cache = data
                else:
                    voice_cache = {}
        else:
            voice_cache = {}
    except Exception:
        # 壊れていたら初期化
        voice_cache = {}


def save_voice_cache() -> None:
    """音声キャッシュを JSON に保存（原子置換）。"""
    _ensure_dirs()
    tmp = VOICE_CACHE_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(voice_cache, f, ensure_ascii=False, indent=2)
    os.replace(tmp, VOICE_CACHE_FILE)


def set_cache_entry(text: str, path: str, speaker_id: int | None = None, style_id: int | None = None) -> None:
    """テキストに対応するWAVパスを登録し、サイズ/最終アクセスも更新して保存する."""
    size = 0
    try:
        size = os.path.getsize(path)
    except FileNotFoundError:
        pass
    voice_cache[text] = {
        "file": path,
        "size": size,
        "speaker_id": speaker_id,
        "style_id": style_id,
        "last_access": datetime.now(timezone.utc).isoformat(),
    }
    save_voice_cache()


def touch_cache_entry(text: str) -> None:
    """既存のエントリの最終アクセス時刻を更新する."""
    if text in voice_cache:
        voice_cache[text]["last_access"] = datetime.now(timezone.utc).isoformat()
        # 頻繁保存は避け、必要に応じて明示保存


def get_cached_path_by_text(text: str) -> str | None:
    """テキストに対応するWAVのファイルパスを返す（なければ None）。"""
    ent = voice_cache.get(text)
    if not ent:
        return None
    return ent.get("file")


def run_cache_gc() -> None:
    """合計サイズが上限超過なら LRU で古い音声ファイルから削除する."""
    # 合計サイズと (text, entry) をリスト化
    items: list[tuple[str, Dict[str, Any]]] = []
    total = 0
    for txt, ent in voice_cache.items():
        size = ent.get("size")
        if not isinstance(size, int) or size <= 0:
            try:
                size = os.path.getsize(ent.get("file", ""))
            except Exception:
                size = 0
            ent["size"] = size
        total += size
        items.append((txt, ent))

    if total <= MAX_CACHE_SIZE:
        return  # 余裕あり

    # LRU で古い順に削除
    def _parse_dt(s: str) -> datetime:
        try:
            return datetime.fromisoformat(s)
        except Exception:
            return datetime.min

    items.sort(key=lambda t: _parse_dt(t[1].get("last_access", "")))  # 昔→新

    for txt, ent in items:
        path = ent.get("file")
        try:
            if path:
                os.remove(path)
        except FileNotFoundError:
            pass
        finally:
            total -= ent.get("size", 0)
            voice_cache.pop(txt, None)
            if total <= MAX_CACHE_SIZE * 0.8:  # 少し余裕をつくる
                break
    save_voice_cache()


# モジュール import 時にロード
load_voice_cache()