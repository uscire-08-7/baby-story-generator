"""
台灣寶寶睡前故事生成器 - 測試
"""

import os
import pytest
from unittest.mock import patch, MagicMock

# 設定測試用環境變數（必須在 import main 之前）
os.environ["TAIDE_API_URL"] = "https://test-api.example.com/api/chat/completions"
os.environ["TAIDE_API_KEY"] = "test-key"

from main import app, validate_input, ALLOWED_THEMES


# ===== Fixtures =====

@pytest.fixture
def client():
    """建立測試用 Flask client"""
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


@pytest.fixture
def mock_taide_response():
    """模擬 TAIDE API 成功回應"""
    return {
        "choices": [
            {
                "message": {
                    "content": "從前從前，有一個叫小明的小朋友..."
                }
            }
        ]
    }


# ===== 輸入驗證測試 =====

class TestValidateInput:
    """測試 validate_input 函數"""

    def test_valid_input(self):
        """有效輸入應該通過驗證"""
        is_valid, error = validate_input("小明", "可愛的小動物")
        assert is_valid is True
        assert error == ""

    def test_valid_english_name(self):
        """英文名字應該通過驗證"""
        is_valid, error = validate_input("David", "台灣夜市")
        assert is_valid is True

    def test_valid_mixed_name(self):
        """中英混合名字應該通過驗證"""
        is_valid, error = validate_input("小明 David", "魔法與夢想")
        assert is_valid is True

    def test_empty_name(self):
        """空名字應該被拒絕"""
        is_valid, error = validate_input("", "可愛的小動物")
        assert is_valid is False
        assert "請輸入寶貝的名字" in error

    def test_name_too_long(self):
        """過長的名字應該被拒絕"""
        long_name = "a" * 21
        is_valid, error = validate_input(long_name, "可愛的小動物")
        assert is_valid is False
        assert "長度不能超過" in error

    def test_name_with_special_chars(self):
        """含有特殊字元的名字應該被拒絕"""
        is_valid, error = validate_input("小明<>", "可愛的小動物")
        assert is_valid is False
        assert "只能包含中文、英文、數字" in error

    def test_invalid_theme(self):
        """無效的主題應該被拒絕"""
        is_valid, error = validate_input("小明", "無效主題")
        assert is_valid is False
        assert "請選擇有效的故事主題" in error

    def test_all_valid_themes(self):
        """所有預設主題都應該通過驗證"""
        for theme in ALLOWED_THEMES:
            is_valid, error = validate_input("測試", theme)
            assert is_valid is True, f"主題 '{theme}' 應該有效"


# ===== 路由測試 =====

class TestRoutes:
    """測試 Flask 路由"""

    def test_home_page(self, client):
        """首頁應該返回 200"""
        response = client.get("/")
        assert response.status_code == 200
        assert "台灣寶寶睡前故事" in response.data.decode("utf-8")

    def test_health_check(self, client):
        """健康檢查應該返回 ok"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.get_json()
        assert data["status"] == "ok"


# ===== 故事生成 API 測試 =====

class TestGenerateStory:
    """測試故事生成 API"""

    def test_missing_json_body(self, client):
        """缺少 JSON body 應該返回 400"""
        response = client.post("/generate", content_type="application/json")
        assert response.status_code == 400

    def test_invalid_name(self, client):
        """無效的名字應該返回 400"""
        response = client.post("/generate", json={
            "child_name": "<script>",
            "theme": "可愛的小動物"
        })
        assert response.status_code == 400
        data = response.get_json()
        assert data["success"] is False

    def test_invalid_theme(self, client):
        """無效的主題應該返回 400"""
        response = client.post("/generate", json={
            "child_name": "小明",
            "theme": "駭客攻擊"
        })
        assert response.status_code == 400
        data = response.get_json()
        assert data["success"] is False

    @patch("main.requests.post")
    def test_successful_generation(self, mock_post, client, mock_taide_response):
        """成功生成故事"""
        mock_post.return_value = MagicMock(
            status_code=200,
            json=lambda: mock_taide_response
        )

        response = client.post("/generate", json={
            "child_name": "小明",
            "theme": "可愛的小動物"
        })

        assert response.status_code == 200
        data = response.get_json()
        assert data["success"] is True
        assert "小明" in mock_post.call_args[1]["json"]["messages"][0]["content"]

    @patch("main.requests.post")
    def test_api_error(self, mock_post, client):
        """TAIDE API 錯誤應該返回友善訊息"""
        mock_post.return_value = MagicMock(
            status_code=500,
            text="Internal Server Error"
        )

        response = client.post("/generate", json={
            "child_name": "小明",
            "theme": "可愛的小動物"
        })

        assert response.status_code == 200  # 我們返回 200 但 success=False
        data = response.get_json()
        assert data["success"] is False
        assert "暫時無法使用" in data["error"]
        # 確保沒有洩漏內部錯誤
        assert "Internal Server Error" not in data.get("error", "")
        assert "detail" not in data

    @patch("main.requests.post")
    def test_timeout(self, mock_post, client):
        """API 超時應該返回友善訊息"""
        import requests
        mock_post.side_effect = requests.exceptions.Timeout()

        response = client.post("/generate", json={
            "child_name": "小明",
            "theme": "可愛的小動物"
        })

        data = response.get_json()
        assert data["success"] is False
        assert "超時" in data["error"]

    @patch("main.requests.post")
    def test_network_error(self, mock_post, client):
        """網路錯誤應該返回友善訊息"""
        import requests
        mock_post.side_effect = requests.exceptions.ConnectionError()

        response = client.post("/generate", json={
            "child_name": "小明",
            "theme": "可愛的小動物"
        })

        data = response.get_json()
        assert data["success"] is False
        assert "無法連接" in data["error"]


# ===== 安全性測試 =====

class TestSecurity:
    """測試安全性相關功能"""

    def test_xss_prevention_in_name(self, client):
        """XSS 攻擊應該被輸入驗證阻擋"""
        response = client.post("/generate", json={
            "child_name": "<script>alert('xss')</script>",
            "theme": "可愛的小動物"
        })
        assert response.status_code == 400

    def test_sql_injection_prevention(self, client):
        """SQL injection 應該被輸入驗證阻擋"""
        response = client.post("/generate", json={
            "child_name": "'; DROP TABLE users; --",
            "theme": "可愛的小動物"
        })
        assert response.status_code == 400

    @patch("main.requests.post")
    def test_no_sensitive_info_leak(self, mock_post, client):
        """錯誤回應不應該洩漏敏感資訊"""
        mock_post.return_value = MagicMock(
            status_code=500,
            text="Database connection failed: password=secret123"
        )

        response = client.post("/generate", json={
            "child_name": "小明",
            "theme": "可愛的小動物"
        })

        data = response.get_json()
        response_str = str(data)
        assert "secret123" not in response_str
        assert "password" not in response_str
        assert "Database" not in response_str
