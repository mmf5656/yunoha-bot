# Yunoha Bot v0.1.5

VoiceVox と OpenAI を使った読み上げ/会話 Discord Bot、ゆのはちゃん

## 機能概要

- Discord 上のテキストを読み上げ（VoiceVox WAV 生成 →ボイスチャットで再生）
- ChatGPT を使った会話（単発コマンド）
- サーバーごとのセッション設定と音声キャッシュの永続化

## 前提条件

- Python 3.10+
- FFmpeg
- VoiceVox エンジン（ローカル）
- Discord Bot トークン
- OpenAI API キー（リクエストを投げる場合必要）

## セットアップ

1. 環境構築
```bash
# 仮想環境作成
python -m venv .venv
# Windowsa
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

# 依存関係インストール（開発ツール込み）
pip install -e .[dev]
```

2. 設定ファイル
`.env` をプロジェクトルートに作成:
```env
DISCORD_TOKEN=your_discord_token
OPENAI_API_KEY=your_openai_key
VOICEVOX_HOST=http://127.0.0.1:50021

# 任意（必要に応じて）
BOT_PREFIX=yunoha_
DEFAULT_SPEAKER_ID=1
READ_MAX_CHARS=140
MAX_CACHE_SIZE=2000000000
```

## 実行方法

1. VoiceVox エンジンを起動
2. Bot 起動:
```bash
python .\yunoha-bot.py
```
- Ctrl+C で終了（合成/再生タスクをクリーンアップ）
- ログ: `logs/yunoha.log`

## 使い方（コマンド）

- `yunoha_join` … 読み上げ対象のテキストチャンネルと VC を紐付けて参加
- `yunoha_disconnect` … VC を離脱（読み上げキュー／タスクを停止）
- `yunoha_settings_set_readmax <数値>` … 読み上げ最大文字数（セッション中）
- `yunoha_clearqueue [stop_current:true]` … 合成/再生キューをクリア（再生中停止も可）
- 会話: `yunoha_ai_singletalk` / `yunoha_ai_singletalk2`（AIモデルやふわふわした応答の切替可能）

## アーキテクチャ概要

- core/
  - `client.py` … Bot 起動、コマンド同期、合成/再生タスクの一括停止
  - `events.py` … 旧イベント実装（読み上げは cogs/events.py）
- cogs/
  - `vc.py` … VC 参加/離脱、読み上げ。合成キュー（text）と再生キュー（wav パス）。
  - `events.py` … 対象チャンネルの投稿を合成キューへ投入
  - `gpt_single.py` … 単発会話コマンド
- services/
  - `voicevox_client.py` … VoiceVox 連携（/audio_query, /synthesis, WAV 保存）
  - `openai_client.py` … OpenAI クライアント
- models/
  - `cache.py` … 接続管理（サーバー(guild)単位）、音声キャッシュ（JSON 永続化）
- ログ
  - `logging_conf.py` … コンソール+ファイルでログ設定

## 永続キャッシュ（音声）

- 保存先: `storage/voices/` （WAV）、`storage/voices/cache.json` （メタデータ）
- 概要: 同一テキスト読み上げはキャッシュを再利用。容量はLRUで制御（`MAX_CACHE_SIZE`）

メタデータ例：
```json
{
  "こんにちは！": {
    "file": "storage/voices/yunoha_20250923_230102.wav",
    "size": 123456,
    "speaker_id": 1,
    "style_id": null,
    "last_access": "2025-09-23T23:01:22.345678+00:00"
  }
}
```

## トラブルシューティング

- 音声が再生されない
  - VoiceVox サーバーが起動しているか確認
  - `VOICEVOX_HOST` の設定確認
  - FFmpeg が PATH にあるか確認
  - Bot に VC 権限があるか確認
- OpenAI のエラー
  - API キー、使用モデルの有効性確認
  - レート制限/一時障害を確認

## セキュリティ

- `.env` は `.gitignore` 済。トークン/API キーはコードに埋め込まない

---

# 技術選定（v0.1.5 時点）

- 応答モデル: 既定 `gpt-5-mini`。即応時は `gpt-5-nano`。
- 音声認識（任意）: オンラインでは `gpt-4o(-mini)-transcribe` を第一候補。Whisperも候補。
- 連続会話: 当面はスレッド管理（Assistants/Threads）。
- TTS: VoiceVox。将来的に声パラメータをユーザー別に保存・適用。
- 感情推定（任意）: BERT系モデルで全体を推定。将来的にはセグメント単位で推定。
- 読み上げ辞書: まず正規表現置換（サーバー辞書＋ユーザー辞書）。将来は かな/アクセント指定に拡張。

# ロードマップ

## v0.2（辞書・プロファイル・安定化）
- ユーザー別 TTS プロファイルにより、声質にカスタマイズ性の追加
- 読み上げ単語辞書（サーバー辞書＋ユーザー辞書）
- キュー前処理による読み上げ体験の向上: 辞書適用→長文分割→合成キュー投入（分割閾値の設定）
- 音声キャッシュキー拡張: (speaker,style,speed,pitch,inton,text_hash)等

## v0.3（Q&A と監視性）
- キャッシュ容量・ヒット率の可視化と手動掃除
- ログ整備: VoiceVox 未起動等
任意
- 文章の軽量感情推定（ローカル BERT）→ 感情マッピング（joy/anger/sadness/neutral）
- セグメント分割感情推定: 文を節で分割 →節ごとに感情推定 →アクセント/疑問形調整
  - どの程度実用に足るかが推測不能のため。

## v0.4（連続会話と RAG の土台）

必須
- Thread 管理: guild→thread_id 永続保持。直近 n 件を自動添付（トークン数上限と要約）
- Retrieval の土台: faiss/chromadb を `services/vector_store.py` に追加（`FEATURE_RETRIEVAL=true` で有効化）
- プロンプトビルダ: 直近ログ + 類似 Top-k を system/assistant としてプロンプトに加える

## v?（リアルタイム会話β）

任意（β）
- VC リアルタイム会話: `gpt-4o(-mini)-transcribe →gpt-5-mini(nano) →VoiceVox`。
  - `gpt-realtime` は次点で。カスタマイズ性が低そう。
受入基準
- 往復遅延が会話体験として許容されるか否か。2秒程度？

# リスクと手当

- 循環 import/起動順: Cog 登録は `start_bot()` の静的 import で担保。将来は“自動検出＋遅延登録”へ
- 音声キャッシュ膨張: LRU + 容量ヒステリシス（上限→80% まで削る）。
- 辞書性能: まずは正規表現置換（キー長順）。（10k 語規模になったら Aho–Corasick等へ差し替え？）