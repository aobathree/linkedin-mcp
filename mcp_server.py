#!/usr/bin/env python3
"""LinkedIn MCP Server — Cursor からプロフィール取得・認証"""

from fastmcp import FastMCP

from linkedin_api import (
    LinkedInAuthError,
    LinkedInConfigError,
    authenticate,
    get_auth_status,
    get_my_profile,
)

mcp = FastMCP(
    name="linkedin",
    instructions=(
        "LinkedIn OpenID Connect API 経由で、認証済みメンバーの基本プロフィールを取得します。"
        "初回またはトークン期限切れ時は linkedin_authenticate を実行してください。"
    ),
)


@mcp.tool
def linkedin_get_profile() -> dict:
    """認証済み LinkedIn メンバーの基本プロフィールを取得する（名前・メール・写真・sub）。"""
    try:
        profile = get_my_profile()
        return {"ok": True, "profile": profile}
    except LinkedInConfigError as exc:
        return {"ok": False, "error": "config", "message": str(exc)}
    except LinkedInAuthError as exc:
        return {
            "ok": False,
            "error": "auth_required",
            "message": str(exc),
            "hint": "linkedin_authenticate ツールを実行してください。",
        }
    except Exception as exc:
        return {"ok": False, "error": "api", "message": str(exc)}


@mcp.tool
def linkedin_authenticate() -> dict:
    """ブラウザで LinkedIn OAuth 認証を行い、アクセストークンを保存する。"""
    try:
        return {"ok": True, **authenticate()}
    except LinkedInConfigError as exc:
        return {"ok": False, "error": "config", "message": str(exc)}
    except LinkedInAuthError as exc:
        return {"ok": False, "error": "auth", "message": str(exc)}
    except Exception as exc:
        return {"ok": False, "error": "unknown", "message": str(exc)}


@mcp.tool
def linkedin_auth_status() -> dict:
    """保存済み LinkedIn トークンの状態（有効期限など）を確認する。"""
    try:
        return {"ok": True, **get_auth_status()}
    except Exception as exc:
        return {"ok": False, "error": "unknown", "message": str(exc)}


if __name__ == "__main__":
    mcp.run()
