#!/usr/bin/env python3
"""LinkedIn 基本プロフィール取得（OpenID Connect）"""

import json
import sys

from linkedin_api import LinkedInConfigError, authenticate, get_my_profile, get_auth_status


def main():
    try:
        status = get_auth_status()
        if not status["authenticated"]:
            print("有効なトークンがありません。OAuth 認証を開始します...\n")
            result = authenticate()
            print(result["message"])
            profile = get_my_profile()
        else:
            print("=== LinkedIn 基本プロフィール取得 ===\n")
            print(f"トークン有効（残り {status.get('expires_in_seconds', '?')} 秒）\n")
            profile = get_my_profile()

        print("--- プロフィール ---")
        print(json.dumps(profile, indent=2, ensure_ascii=False))
        print("\n取得完了。")
    except LinkedInConfigError as exc:
        print(f"エラー: {exc}")
        print("  copy .env.example .env  →  .env を編集")
        sys.exit(1)
    except Exception as exc:
        print(f"エラー: {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()
