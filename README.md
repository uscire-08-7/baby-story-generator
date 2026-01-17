# 🌙 台灣寶寶睡前故事生成器

使用 TAIDE LX 8B（台灣自主研發 AI 模型）為小朋友生成溫馨的睡前故事。

## 架構說明

```
用戶瀏覽器
    ↓
Zeabur（這個專案）
    ↓ 呼叫 API
Glows.ai TAIDE LX 8B（GPU 推理服務）
    ↓
回傳故事
```

## 部署步驟

### 1. 設定 Glows.ai TAIDE 服務

1. 登入 Glows.ai
2. 選擇 **TAIDE LX 8B WebUI** Image
3. 選擇 RTX 4090 機器
4. 開機並測試 WebUI 是否正常
5. 設定 **Auto Deploy**，取得 API URL

### 2. 部署到 Zeabur

1. 把這個專案上傳到 GitHub
2. 登入 Zeabur，連接你的 GitHub
3. 選擇這個 Repository
4. 設定環境變數：
   - `TAIDE_API_URL`: 你的 Glows.ai API URL
   - `TAIDE_API_KEY`: 如果需要的話
5. 部署！

### 3. 環境變數說明

| 變數名稱 | 說明 | 範例 |
|---------|------|------|
| TAIDE_API_URL | Glows.ai 的 API 端點 | https://tw-05.sgw.glows.ai:3017/d/xxxxx/api/chat/completions |
| TAIDE_API_KEY | API 金鑰（如需要） | sk-xxxxx |
| PORT | 服務埠號（通常自動設定） | 8080 |

## 本地測試

```bash
# 安裝依賴
pip install -r requirements.txt

# 設定環境變數
export TAIDE_API_URL="你的API地址"

# 啟動服務
python main.py
```

然後打開瀏覽器訪問 http://localhost:8080

## 技術說明

- **後端**: Python Flask
- **前端**: 純 HTML/CSS/JavaScript（無框架）
- **AI 模型**: TAIDE LX 8B（基於 Llama 3，台灣國科會開發）
- **部署**: Zeabur PaaS
- **GPU 服務**: Glows.ai

## 授權

MIT License

---

Made with ❤️ for Taiwan's babies 🇹🇼
