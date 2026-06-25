# linkedin-mcp

LinkedIn OpenID Connect API を [Model Context Protocol (MCP)](https://modelcontextprotocol.io/) 経由で利用する Python サーバーです。Cursor などの MCP クライアントから、**認証済みメンバー自身の基本プロフィール**（名前・メール・写真・メンバー ID）を取得できます。

## 機能

| MCP ツール | 説明 |
|-----------|------|
| `linkedin_authenticate` | ブラウザで OAuth 認証し、アクセストークンをローカルに保存 |
| `linkedin_get_profile` | 基本プロフィールを取得（`/v2/userinfo`） |
| `linkedin_auth_status` | トークンの有効期限などを確認 |

CLI スクリプト `fetch_profile.py` も同梱しています。

## 前提条件

- Python 3.11+
- LinkedIn Developer アプリ（下記手順で作成）
- Cursor など MCP 対応クライアント（任意）

---

## LinkedIn Developer でアプリを作成する手順

基本プロフィール取得には **Sign In with LinkedIn using OpenID Connect** が必要です。

### Step 1: Developer Portal にアクセス

1. [LinkedIn Developers](https://www.linkedin.com/developers/) にログイン
2. **My Apps** → **Create app**

### Step 2: Create App フォームを入力

| 項目 | 入力例 | 備考 |
|------|--------|------|
| **App name** * | `My Profile Reader` | 任意の名前 |
| **LinkedIn Page** * | `Default Company Page for Individual Developer` | 検索して選択。個人開発者向けのデフォルトページ |
| **Privacy policy URL** | （空欄可） | フォーム上は任意。後から OAuth 画面で求められる場合あり |
| **App logo** * | 100px 以上の正方形画像 | 任意の画像で可 |

> **個人利用の場合:** 会社ページを新規作成する必要はありません。LinkedIn Page 欄に `Default Company Page for Individual Developer` と入力して選択してください。

3. 利用規約に同意 → **Create app**

### Step 3: Product を追加

1. 作成したアプリを開く
2. **Products** タブ
3. **Sign In with LinkedIn using OpenID Connect** の **Request access** をクリック
4. 「Success. This product has been provisioned...」と表示されれば OK

### Step 4: Auth 設定

**Auth** タブで以下を設定します。

| 項目 | 設定値 |
|------|--------|
| **Redirect URLs** | `http://localhost:8080/callback` |
| **Client ID** | （`.env` にコピー） |
| **Client Secret** | Show → コピー → `.env` に保存 |

Redirect URL は `.env` の `LINKEDIN_REDIRECT_URI` と**完全一致**させてください。

### Step 5: 取得できるデータ

OpenID Connect（スコープ: `openid profile email`）で取得できるのは以下のみです。

- `sub`（メンバー ID）
- `name`, `given_name`, `family_name`
- `email`, `email_verified`
- `picture`（プロフィール写真 URL）
- `locale`

職歴・スキル・投稿・アナリティクス等は **Community Management API** など別 Product の申請・承認が必要です。

---

## セットアップ

```bash
git clone https://github.com/aobathree/linkedin-mcp.git
cd linkedin-mcp

python -m venv .venv
# Windows
.venv\Scripts\pip install -r requirements.txt
# macOS / Linux
source .venv/bin/activate && pip install -r requirements.txt

cp .env.example .env
# .env を編集して Client ID / Secret を設定
```

### `.env` の例

```env
LINKEDIN_CLIENT_ID=your_client_id_here
LINKEDIN_CLIENT_SECRET=your_client_secret_here
LINKEDIN_REDIRECT_URI=http://localhost:8080/callback
```

---

## Cursor への MCP 登録

`~/.cursor/mcp.json`（Windows: `%USERPROFILE%\.cursor\mcp.json`）に追加します。パスは clone 先に合わせて変更してください。

```json
{
  "mcpServers": {
    "linkedin": {
      "command": "/path/to/linkedin-mcp/.venv/bin/python",
      "args": ["/path/to/linkedin-mcp/mcp_server.py"],
      "cwd": "/path/to/linkedin-mcp"
    }
  }
}
```

Windows の例:

```json
{
  "mcpServers": {
    "linkedin": {
      "command": "C:\\path\\to\\linkedin-mcp\\.venv\\Scripts\\python.exe",
      "args": ["C:\\path\\to\\linkedin-mcp\\mcp_server.py"],
      "cwd": "C:\\path\\to\\linkedin-mcp"
    }
  }
}
```

Cursor を再起動後、チャットで次のように依頼します。

1. `linkedin_authenticate` を実行（初回のみ・ブラウザで認証）
2. `linkedin_get_profile` でプロフィール取得

---

## CLI での利用

```bash
.venv/Scripts/python fetch_profile.py   # Windows
python fetch_profile.py                 # macOS / Linux
```

トークンが未保存の場合は OAuth フローを開始します。保存済みの場合は再認証なしで取得します。

---

## ファイル構成

```
linkedin-mcp/
├── mcp_server.py       # MCP サーバー
├── linkedin_api.py     # OAuth / API クライアント
├── fetch_profile.py    # CLI
├── requirements.txt
├── .env.example
└── README.md
```

トークンは `.linkedin_token.json` に保存されます（git 除外済み）。

---

## セキュリティ

- `.env` と `.linkedin_token.json` を **git にコミットしない**でください
- Client Secret は Developer Portal で再生成可能です
- この MCP は**認証したメンバー自身のデータ**のみ取得します

---

## 参考リンク

- [Sign In with LinkedIn using OpenID Connect](https://learn.microsoft.com/en-us/linkedin/consumer/integrations/self-serve/sign-in-with-linkedin-v2)
- [LinkedIn Developers](https://www.linkedin.com/developers/)

---

## License

MIT
