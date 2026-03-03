"""
IMEIチェッカー サンプルサーバー
================================
初心者向けのシンプルな実装例です。
FastAPI + uvicorn で動作します。

起動方法:
  pip install fastapi uvicorn
  uvicorn server:app --reload --port 8000

フロントエンド(index.html)の設定:
  const API_BASE = 'http://localhost:8000';
"""

import uuid
import time
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List
import os

# FastAPIの準備
app = FastAPI(title="IMEIチェッカー API", version="1.0.0")

# 画面(フロントエンド)からの通信を許可する設定
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 本番環境ではフロントエンドのURLを指定します
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 一時的にデータを保存する箱（本番ではデータベースを使います）
db = {}

# 静的ファイル（index.html）を配信する設定
# server.py と同じフォルダにある index.html を配信します
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

@app.get("/")
def serve_index():
    return FileResponse(os.path.join(BASE_DIR, "index.html"))


# ==========================================
# 1. 設定取得 API
# 画面を開いた時に呼ばれます
# ==========================================
@app.get("/api/imeiChecker/config/")
def get_config():
    return {
        "available_carriers": [
            {"key": "docomo",   "name": "docomo",   "default": True,  "disabled": False},
            {"key": "au",       "name": "au",       "default": True,  "disabled": False},
            {"key": "softbank", "name": "SoftBank", "default": True,  "disabled": False},
            {"key": "rakuten",  "name": "楽天",     "default": True,  "disabled": False},
            {"key": "ymobile",  "name": "Y!mobile", "default": False, "disabled": False},
            {"key": "mineo",    "name": "mineo",    "default": False, "disabled": False},
        ],
        "statuses": {
            "ok":         "○",
            "ng":         "×",
            "unknown":    "－",
            "processing": "処理中"
        },
        "updates": [
            "2025-03-03: テストサーバーを公開しました"
        ],
        "retry_interval":       3000,   # 3秒ごとに結果を聞きに来るように設定
        "is_under_maintenance": False,
        "display_update_count": 10,
        "imei_limit_count":     20,
        "supported_imei_rbi":   ["35", "86", "01", "49"],
        "is_activate_recaptcha": False,
        "is_disable_apple_link": False,
        "is_direct":            False,
        "api_path":             "/api/imeiChecker/submit/",
        "captcha_key":          "",
        "reservation": {
            "hash":         "",
            "is_completed": False
        }
    }


# ==========================================
# 2. IMEI 送信 API
# 「予約する」ボタンを押した時に呼ばれます
# ==========================================

# 画面から送られてくるデータの形を定義
class SubmitRequest(BaseModel):
    imei: List[str]
    checkCarriers: List[str]
    recaptchaToken: str = ""  # reCAPTCHA使用時のみ

@app.post("/api/imeiChecker/submit/")
def submit_imei(request: SubmitRequest):
    # 受付番号（ハッシュ）をランダムに作成
    hash_id = str(uuid.uuid4()).replace("-", "")[:16]

    # ここで実際のチェック処理を始めますが、今回はモック（仮の処理）にします
    # 本来はここで各キャリアのサイトにアクセスして結果を調べます

    # とりあえず「処理中」として保存しておく
    db[hash_id] = {
        "status":     "processing",
        "imei_list":  request.imei,
        "carriers":   request.checkCarriers,
        "created_at": time.time()  # 予約した時間を記録
    }

    return {
        "error": False,
        "hash":  hash_id
    }


# ==========================================
# 3. 結果取得 API
# 画面が結果を聞きに来た時に呼ばれます
# ==========================================
@app.get("/api/imeiChecker/retrieve/{hash_id}/")
def retrieve_result(hash_id: str):
    # 受付番号が存在するか確認
    if hash_id not in db:
        return {"error": True, "reason": "予約が見つかりません。"}

    reservation = db[hash_id]

    # 予約してから5秒経ったか確認（実際の処理にかかる時間の代わり）
    elapsed_time = time.time() - reservation["created_at"]

    if elapsed_time < 5:
        # まだ5秒経っていない場合は「処理中」と返す
        return {"error": True, "reason": "処理中です。しばらくお待ちください。"}

    # =====================================================
    # ここが実際のチェック処理を書く場所です
    # 今はテスト用として、IMEIの最後の数字で○/×を決めています
    # =====================================================
    result_data = {}
    for imei in reservation["imei_list"]:
        result_data[imei] = {}
        for carrier in reservation["carriers"]:
            # テスト用: IMEIの最後の数字が偶数なら○、奇数なら×
            last_digit = int(imei[-1])
            if last_digit % 2 == 0:
                result_data[imei][carrier] = "ok"      # 制限なし
            elif last_digit % 3 == 0:
                result_data[imei][carrier] = "ng"      # 制限あり
            else:
                result_data[imei][carrier] = "unknown" # 不明

    # 使い終わった予約データを削除
    del db[hash_id]

    # 結果を返す
    return {
        "error":        False,
        "result":       result_data,
        "processed_at": time.strftime('%Y-%m-%d %H:%M:%S')
    }
