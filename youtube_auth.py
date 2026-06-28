"""
YouTube OAuth2 - Kanal Bazlı Refresh Token Üretici

Her kanal için bir kez çalıştır:
    python youtube_auth.py --channel personal_finance
    python youtube_auth.py --channel legal_education
    python youtube_auth.py --channel ai_tools
    python youtube_auth.py --channel health_longevity
    python youtube_auth.py --channel business

Tarayıcıda ilgili YouTube hesabına giriş yap → izin ver.
Refresh token otomatik olarak .env'e yazılır.
"""

import os
import sys
import argparse
from pathlib import Path
from dotenv import load_dotenv

ENV_PATH = Path(__file__).parent / ".env"
load_dotenv(ENV_PATH)

CHANNEL_ENV_KEYS = {
    "personal_finance": "YOUTUBE_REFRESH_TOKEN_PERSONAL_FINANCE",
    "legal_education":  "YOUTUBE_REFRESH_TOKEN_LEGAL_EDUCATION",
    "ai_tools":         "YOUTUBE_REFRESH_TOKEN_AI_TOOLS",
    "health_longevity": "YOUTUBE_REFRESH_TOKEN_HEALTH_LONGEVITY",
    "business":         "YOUTUBE_REFRESH_TOKEN_BUSINESS",
}

CHANNEL_NAMES = {
    "personal_finance": "WealthShorts",
    "legal_education":  "LawShorts",
    "ai_tools":         "AIShorts",
    "health_longevity": "HealthShorts",
    "business":         "BizShorts",
}

def get_refresh_token(channel_key: str):
    suffix        = channel_key.upper()
    CLIENT_ID     = os.getenv(f"YOUTUBE_CLIENT_ID_{suffix}", "")
    CLIENT_SECRET = os.getenv(f"YOUTUBE_CLIENT_SECRET_{suffix}", "")
    REDIRECT_URI  = os.getenv("YOUTUBE_REDIRECT_URI", "http://localhost:8080")

    if not CLIENT_ID or "YOUR_CLIENT_ID" in CLIENT_ID:
        print(f"HATA: .env dosyasına YOUTUBE_CLIENT_ID_{suffix} ve YOUTUBE_CLIENT_SECRET_{suffix} gir.")
        sys.exit(1)

    channel_name = CHANNEL_NAMES[channel_key]
    env_key      = CHANNEL_ENV_KEYS[channel_key]

    print(f"\n{'='*60}")
    print(f"Kanal: {channel_name} ({channel_key})")
    print(f"Tarayıcıda bu kanalın YouTube hesabına giriş yap!")
    print(f"{'='*60}\n")

    from google_auth_oauthlib.flow import InstalledAppFlow

    client_config = {
        "installed": {
            "client_id":     CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "redirect_uris": [REDIRECT_URI, "urn:ietf:wg:oauth:2.0:oob"],
            "auth_uri":      "https://accounts.google.com/o/oauth2/auth",
            "token_uri":     "https://oauth2.googleapis.com/token",
        }
    }

    flow  = InstalledAppFlow.from_client_config(
        client_config,
        scopes=["https://www.googleapis.com/auth/youtube.upload"]
    )
    creds = flow.run_local_server(port=8080, prompt="consent", access_type="offline")

    token = creds.refresh_token
    print(f"\n✅ Refresh token alındı: {token[:20]}...")

    # .env dosyasını güncelle
    content   = ENV_PATH.read_text(encoding="utf-8")
    new_lines = []
    updated   = False
    for line in content.splitlines():
        if line.startswith(f"{env_key}="):
            new_lines.append(f"{env_key}={token}")
            updated = True
        else:
            new_lines.append(line)

    if not updated:
        new_lines.append(f"{env_key}={token}")

    ENV_PATH.write_text("\n".join(new_lines), encoding="utf-8")
    print(f"✅ .env güncellendi → {env_key}")
    return token


def main():
    parser = argparse.ArgumentParser(description="YouTube OAuth2 Token Üretici")
    parser.add_argument(
        "--channel",
        choices=list(CHANNEL_ENV_KEYS.keys()),
        help="Token alınacak kanal"
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Tüm kanallar için sırayla token al"
    )
    args = parser.parse_args()

    if args.all:
        for key in CHANNEL_ENV_KEYS:
            existing = os.getenv(CHANNEL_ENV_KEYS[key], "")
            if existing:
                print(f"⏭️  {CHANNEL_NAMES[key]} zaten token'a sahip, atlıyorum.")
                cont = input("   Yeniden almak ister misin? (e/H): ").strip().lower()
                if cont != "e":
                    continue
            get_refresh_token(key)
            if key != list(CHANNEL_ENV_KEYS.keys())[-1]:
                input("\nSonraki kanal için Enter'a bas (tarayıcıdan çıkış yap)...")
    elif args.channel:
        get_refresh_token(args.channel)
    else:
        print("Kullanım:")
        print("  python youtube_auth.py --channel ai_tools")
        print("  python youtube_auth.py --all")
        print(f"\nMevcut kanallar: {', '.join(CHANNEL_ENV_KEYS.keys())}")


if __name__ == "__main__":
    main()
