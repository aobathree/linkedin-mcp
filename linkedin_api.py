"""LinkedIn OpenID Connect API クライアント（OAuth + プロフィール取得）"""

from __future__ import annotations

import json
import os
import secrets
import time
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from threading import Thread

import requests
from dotenv import load_dotenv

load_dotenv()

CLIENT_ID = os.getenv("LINKEDIN_CLIENT_ID", "")
CLIENT_SECRET = os.getenv("LINKEDIN_CLIENT_SECRET", "")
REDIRECT_URI = os.getenv("LINKEDIN_REDIRECT_URI", "http://localhost:8080/callback")
SCOPES = "openid profile email"
TOKEN_FILE = Path(__file__).resolve().parent / ".linkedin_token.json"

AUTH_URL = "https://www.linkedin.com/oauth/v2/authorization"
TOKEN_URL = "https://www.linkedin.com/oauth/v2/accessToken"
USERINFO_URL = "https://api.linkedin.com/v2/userinfo"


class LinkedInConfigError(RuntimeError):
    pass


class LinkedInAuthError(RuntimeError):
    pass


def ensure_config() -> None:
    if not CLIENT_ID or not CLIENT_SECRET:
        raise LinkedInConfigError(
            ".env に LINKEDIN_CLIENT_ID と LINKEDIN_CLIENT_SECRET を設定してください。"
        )


def build_auth_url(state: str) -> str:
    params = {
        "response_type": "code",
        "client_id": CLIENT_ID,
        "redirect_uri": REDIRECT_URI,
        "scope": SCOPES,
        "state": state,
    }
    return f"{AUTH_URL}?{urllib.parse.urlencode(params)}"


def exchange_code_for_token(code: str) -> dict:
    response = requests.post(
        TOKEN_URL,
        data={
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": REDIRECT_URI,
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def fetch_userinfo(access_token: str) -> dict:
    response = requests.get(
        USERINFO_URL,
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def save_token(token_data: dict) -> None:
    expires_in = int(token_data.get("expires_in", 5184000))
    payload = {
        "access_token": token_data["access_token"],
        "expires_at": time.time() + expires_in,
        "obtained_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    if "refresh_token" in token_data:
        payload["refresh_token"] = token_data["refresh_token"]
    TOKEN_FILE.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def load_token() -> dict | None:
    if not TOKEN_FILE.exists():
        return None
    try:
        return json.loads(TOKEN_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None


def is_token_valid(token: dict | None = None) -> bool:
    token = token or load_token()
    if not token or "access_token" not in token:
        return False
    expires_at = token.get("expires_at", 0)
    return time.time() < expires_at - 60


def get_auth_status() -> dict:
    token = load_token()
    valid = is_token_valid(token)
    status = {
        "authenticated": valid,
        "token_file": str(TOKEN_FILE),
        "scopes": SCOPES,
        "redirect_uri": REDIRECT_URI,
    }
    if token:
        status["obtained_at"] = token.get("obtained_at")
        status["expires_at"] = token.get("expires_at")
        if token.get("expires_at"):
            remaining = int(token["expires_at"] - time.time())
            status["expires_in_seconds"] = max(0, remaining)
    return status


def get_valid_access_token() -> str:
    token = load_token()
    if is_token_valid(token):
        return token["access_token"]
    raise LinkedInAuthError(
        "有効なアクセストークンがありません。linkedin_authenticate を実行してください。"
    )


def run_oauth_flow(open_browser: bool = True) -> dict:
    ensure_config()
    state = secrets.token_urlsafe(16)
    auth_url = build_auth_url(state)
    result: dict[str, str | None] = {"code": None, "error": None}

    class CallbackHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path != urllib.parse.urlparse(REDIRECT_URI).path:
                self.send_error(404)
                return

            query = urllib.parse.parse_qs(parsed.query)
            if query.get("state", [None])[0] != state:
                result["error"] = "state mismatch"
                self._respond("認証エラー: state が一致しません。", 400)
                return

            if "error" in query:
                result["error"] = query["error"][0]
                self._respond(f"LinkedIn エラー: {result['error']}", 400)
                return

            code = query.get("code", [None])[0]
            if not code:
                result["error"] = "missing code"
                self._respond("認証コードが取得できませんでした。", 400)
                return

            result["code"] = code
            self._respond("認証成功。このタブを閉じて Cursor に戻ってください。", 200)

        def _respond(self, message: str, status: int):
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(
                f"<html><body><h2>{message}</h2></body></html>".encode("utf-8")
            )

        def log_message(self, format, *args):
            pass

    host, port = urllib.parse.urlparse(REDIRECT_URI).netloc.split(":")
    server = HTTPServer((host, int(port)), CallbackHandler)
    thread = Thread(target=server.handle_request, daemon=True)
    thread.start()

    if open_browser:
        webbrowser.open(auth_url)

    thread.join(timeout=120)
    server.server_close()

    if result["error"]:
        raise LinkedInAuthError(result["error"])
    if not result["code"]:
        raise LinkedInAuthError("認証がタイムアウトしました。もう一度実行してください。")

    token_data = exchange_code_for_token(result["code"])
    save_token(token_data)
    return token_data


def authenticate() -> dict:
    token_data = run_oauth_flow(open_browser=True)
    profile = fetch_userinfo(token_data["access_token"])
    return {
        "message": "LinkedIn 認証に成功しました。",
        "auth_status": get_auth_status(),
        "profile_preview": {
            "sub": profile.get("sub"),
            "name": profile.get("name"),
            "email": profile.get("email"),
        },
    }


def get_my_profile() -> dict:
    ensure_config()
    access_token = get_valid_access_token()
    return fetch_userinfo(access_token)
