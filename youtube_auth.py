"""
YouTube OAuth2 - Tek Hesap Token Üretici

Bir kez çalıştır, tüm kanallar bu token ile yönetilir:
    python youtube_auth.py

Tarayıcıda YouTube hesabına giriş yap → izin ver.
Refresh token otomatik olarak .env'e yazılır.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

ENV_PATH = Path(__file__).parent / ".env"
load_dotenv(ENV_PATH)


def main():
    CLIENT_ID     = os.getenv("YOUTUBE_CLIENT_ID", "")
    CLIENT_SECRET = os.getenv("YOUTUBE_CLIENT_SECRET", "")

    if not CLIENT_ID or "YOUR_CLIENT_ID" in CLIENT_ID:
        print("HATA: .env dosyasına YOUTUBE_CLIENT_ID ve YOUTUBE_CLIENT_SECRET gir.")
        return

    print("\n" + "="*60)
    print("YouTube OAuth2 - Tek Hesap Yetkilendirme")
    print("Tarayıcıda tüm kanalların sahibi olan YouTube hesabına giriş yap!")
    print("="*60 + "\n")

    from google_auth_oauthlib.flow import InstalledAppFlow

    client_config = {
        "installed": {
            "client_id":     CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "redirect_uris": ["http://localhost:8090"],
            "auth_uri":      "https://accounts.google.com/o/oauth2/auth",
            "token_uri":     "https://oauth2.googleapis.com/token",
        }
    }

    flow  = InstalledAppFlow.from_client_config(
        client_config,
        scopes=["https://www.googleapis.com/auth/youtube.upload"]
    )
    creds = flow.run_local_server(port=8090, prompt="consent", access_type="offline")

    token = creds.refresh_token
    print(f"\n✅ Refresh token alındı.")

    # .env dosyasını güncelle
    content   = ENV_PATH.read_text(encoding="utf-8")
    new_lines = []
    updated   = False
    for line in content.splitlines():
        if line.startswith("YOUTUBE_REFRESH_TOKEN="):
            new_lines.append(f"YOUTUBE_REFRESH_TOKEN={token}")
            updated = True
        else:
            new_lines.append(line)

    if not updated:
        new_lines.append(f"YOUTUBE_REFRESH_TOKEN={token}")

    ENV_PATH.write_text("\n".join(new_lines), encoding="utf-8")
    print("✅ .env güncellendi → YOUTUBE_REFRESH_TOKEN")
    print("\nArtık tüm kanallar bu hesap üzerinden yükleme yapacak.")
    print("Kanal ID'lerini .env'e girmeyi unutma:")
    print("  YOUTUBE_CHANNEL_ID_BUSINESS=UCxxxxxx")
    print("  YOUTUBE_CHANNEL_ID_AI_TOOLS=UCxxxxxx")
    print("  ... vb.")


if __name__ == "__main__":
    main()
