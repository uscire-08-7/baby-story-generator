"""
台灣寶寶睡前故事生成器 - 後端 API
使用 TAIDE LX 8B 模型生成繁體中文睡前故事
"""

from flask import Flask, render_template, request, jsonify
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.exceptions import BadRequest
import requests
import os
import re
import logging

# 設定日誌
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# ===== Rate Limiting 設定 =====
limiter = Limiter(
    key_func=get_remote_address,
    app=app,
    default_limits=["200 per day", "50 per hour"],  # 全域預設限制
    storage_uri="memory://",  # 使用記憶體儲存（生產環境建議用 Redis）
)

# Rate limit 超過時的自訂錯誤處理
@app.errorhandler(429)
def ratelimit_handler(e):
    logger.warning(f"Rate limit exceeded: {get_remote_address()}")
    return jsonify({
        "success": False,
        "error": "請求太頻繁，請稍後再試"
    }), 429

# ===== 設定區域 =====
TAIDE_API_URL = os.environ.get("TAIDE_API_URL", "")
TAIDE_API_KEY = os.environ.get("TAIDE_API_KEY", "")


def validate_environment():
    """啟動時驗證必要的環境變數"""
    errors = []

    if not TAIDE_API_URL:
        errors.append("TAIDE_API_URL 環境變數未設定")
    elif "你的glows-url" in TAIDE_API_URL or not TAIDE_API_URL.startswith("http"):
        errors.append("TAIDE_API_URL 格式無效，請設定正確的 API URL")

    if errors:
        for error in errors:
            logger.error(f"環境變數錯誤: {error}")
        raise RuntimeError(
            "環境變數設定錯誤，請檢查以下項目:\n" +
            "\n".join(f"  - {e}" for e in errors) +
            "\n\n請參考 .env.example 設定環境變數"
        )

    logger.info(f"環境變數驗證通過，API URL: {TAIDE_API_URL[:30]}...")


# 啟動時驗證環境變數
validate_environment()

# ===== 輸入驗證設定 =====
MAX_NAME_LENGTH = 20
MAX_THEME_LENGTH = 50
# 允許中文、英文、數字、常見標點
ALLOWED_NAME_PATTERN = re.compile(r'^[\u4e00-\u9fff\u3400-\u4dbfa-zA-Z0-9\s\-_]+$')
ALLOWED_THEMES = {
    "可愛的小動物", "勇敢的冒險", "魔法與夢想", "友誼的力量",
    "台灣夜市", "海底世界", "太空探險", "森林精靈",
    "小動物"  # 預設值
}

# ===== 首頁 =====
@app.route("/")
def home():
    return render_template("index.html")

# ===== 輸入驗證函數 =====
def validate_input(child_name: str, theme: str) -> tuple[bool, str]:
    """驗證用戶輸入，返回 (是否有效, 錯誤訊息)"""
    # 驗證名字
    if not child_name:
        return False, "請輸入寶貝的名字"

    if len(child_name) > MAX_NAME_LENGTH:
        return False, f"名字長度不能超過 {MAX_NAME_LENGTH} 個字"

    if not ALLOWED_NAME_PATTERN.match(child_name):
        return False, "名字只能包含中文、英文、數字"

    # 驗證主題（白名單機制）
    if theme not in ALLOWED_THEMES:
        return False, "請選擇有效的故事主題"

    return True, ""


# ===== 生成故事 API =====
@app.route("/generate", methods=["POST"])
@limiter.limit("10 per minute")  # 故事生成：每分鐘最多 10 次
@limiter.limit("30 per hour")    # 每小時最多 30 次
def generate_story():
    try:
        # 取得用戶輸入
        data = request.json
        if not data:
            return jsonify({"success": False, "error": "請提供有效的請求資料"}), 400

        child_name = str(data.get("child_name", "小寶貝")).strip()
        theme = str(data.get("theme", "小動物")).strip()

        # 輸入驗證
        is_valid, error_msg = validate_input(child_name, theme)
        if not is_valid:
            return jsonify({"success": False, "error": error_msg}), 400
        
        # 建立 prompt
        prompt = f"""你是一位溫柔的台灣故事媽媽，請為一個叫「{child_name}」的台灣小朋友，
寫一個關於「{theme}」的溫馨睡前故事。

要求：
1. 使用繁體中文
2. 語氣溫柔、適合 3-6 歲小朋友聽
3. 故事長度約 300-500 字
4. 結尾要有溫馨的晚安祝福
5. 可以加入一些台灣在地元素（如夜市、便利商店、台灣小吃等）

請開始說故事："""

        # 呼叫 TAIDE API
        headers = {
            "Content-Type": "application/json",
        }
        
        # 如果有設定 API Key
        if TAIDE_API_KEY:
            headers["Authorization"] = f"Bearer {TAIDE_API_KEY}"
        
        payload = {
            "model": "taide-lx-8b",  # 模型名稱可能需要調整
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 1000,
            "temperature": 0.8,  # 稍微高一點讓故事更有創意
        }
        
        response = requests.post(
            TAIDE_API_URL,
            headers=headers,
            json=payload,
            timeout=120  # LLM 生成可能需要一些時間
        )
        
        if response.status_code == 200:
            result = response.json()
            # OpenAI 格式的回應
            story = result.get("choices", [{}])[0].get("message", {}).get("content", "")
            return jsonify({"success": True, "story": story})
        else:
            # 記錄詳細錯誤到日誌（不暴露給用戶）
            logger.error(f"TAIDE API 錯誤: status={response.status_code}, response={response.text[:500]}")
            return jsonify({
                "success": False,
                "error": "故事生成服務暫時無法使用，請稍後再試"
            })
            
    except BadRequest:
        # JSON 解析錯誤
        return jsonify({"success": False, "error": "請提供有效的請求資料"}), 400
    except requests.exceptions.Timeout:
        logger.warning("TAIDE API 請求超時")
        return jsonify({"success": False, "error": "故事生成超時，請稍後再試"})
    except requests.exceptions.RequestException as e:
        # 網路相關錯誤
        logger.error(f"網路請求錯誤: {type(e).__name__}: {e}")
        return jsonify({"success": False, "error": "無法連接故事生成服務，請稍後再試"})
    except Exception as e:
        # 記錄詳細錯誤到日誌（不暴露給用戶）
        logger.exception(f"未預期的錯誤: {type(e).__name__}")
        return jsonify({"success": False, "error": "發生未預期的錯誤，請稍後再試"})

# ===== 健康檢查 =====
@app.route("/health")
@limiter.exempt  # 健康檢查不受速率限制
def health():
    return jsonify({"status": "ok"})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port, debug=False)
