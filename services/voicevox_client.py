import datetime, json, os
import aiofiles, httpx
from config import VOICEVOX_HOST, VOICE_DIR

from models import cache


# VOICEVOXが立ち上がってるかの判定
async def is_voicevox_available() -> bool:
    """VoiceVox サーバーに GET /version で到達できるかを確認して True/False を返す。"""
    try:
        async with httpx.AsyncClient(timeout=1.0) as client:
            response = await client.get(f"{VOICEVOX_HOST}/version")
            return response.status_code == 200
    except httpx.RequestError:
        return False


# 音声合成クエリ作成
async def create_audio_query(text: str, speaker_id: int):
    """指定テキストと話者IDで VoiceVox の audio_query を作成して JSON を返す。"""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{VOICEVOX_HOST}/audio_query",
            params={"text": text, "speaker": speaker_id}
        )
        response.raise_for_status()
        return response.json()

# 音声合成
# プロセス：クエリ作成 → 音声生成
async def synthesize_voice(query: dict, speaker_id: int):
    """audio_query を使って音声を合成し、WAV バイナリ(bytes)を返す。"""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{VOICEVOX_HOST}/synthesis",
            params={"speaker": speaker_id},
            data=json.dumps(query),
            headers={"Content-Type": "application/json"}
        )
        response.raise_for_status()
        return response.content

async def make_wav(text: str, speaker_id: int):
    """VoiceVox で WAV を生成して VOICE_DIR に保存し、パスを返す（キャッシュDBへ登録）。"""
    os.makedirs(VOICE_DIR, exist_ok=True)
    dt = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    file = os.path.join(VOICE_DIR, f"yunoha_{dt}.wav")

    query = await create_audio_query(text, speaker_id)
    voice = await synthesize_voice(query, speaker_id)

    async with aiofiles.open(file, "wb") as f:
        await f.write(voice)
    # キャッシュへ登録（JSON 永続化）
    cache.set_cache_entry(text, file, speaker_id=speaker_id, style_id=None)
    cache.run_cache_gc()
    return file