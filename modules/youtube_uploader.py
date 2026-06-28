"""
Modül 5: YouTube Uploader
Tek OAuth hesabıyla farklı kanallara channelId ile video yükler.
"""

import os
import time
from pathlib import Path
from dotenv import load_dotenv

from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from googleapiclient.errors import HttpError

ENV_PATH = Path(__file__).parent.parent / ".env"


def _get_env(key: str) -> str:
    """Her çağrıda .env'den taze okur — Streamlit rerun'larında stale değer dönmez."""
    load_dotenv(ENV_PATH, override=True)
    return os.getenv(key, "")


def _build_youtube_client():
    """Her çağrıda taze credentials ile YouTube client oluşturur."""
    client_id     = _get_env("YOUTUBE_CLIENT_ID")
    client_secret = _get_env("YOUTUBE_CLIENT_SECRET")
    refresh_token = _get_env("YOUTUBE_REFRESH_TOKEN")

    if not client_id or "YOUR_CLIENT_ID" in client_id:
        raise ValueError("YOUTUBE_CLIENT_ID .env'e girilmemiş.")
    if not refresh_token:
        raise ValueError("YOUTUBE_REFRESH_TOKEN eksik. Önce: python youtube_auth.py")

    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret,
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )
    creds.refresh(Request())
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def upload_video(
    channel_key: str,
    video_path: str,
    title: str,
    description: str,
    tags: list[str],
    thumbnail_path: str | None = None,
    category_id: str = "27",
    privacy: str = "public",
) -> dict:
    """
    Belirtilen kanala video yükler.
    channel_key → YOUTUBE_CHANNEL_IDS'den ilgili kanal ID'si alınır.
    """
    if not Path(video_path).exists():
        raise FileNotFoundError(f"Video bulunamadı: {video_path}")

    channel_id = _get_env(f"YOUTUBE_CHANNEL_ID_{channel_key.upper()}")

    youtube = _build_youtube_client()

    shorts_title = title if "#Shorts" in title else f"{title} #Shorts"
    if len(shorts_title) > 100:
        shorts_title = title[:96] + " #Sh"

    shorts_description = f"{description}\n\n#Shorts #Short"

    body = {
        "snippet": {
            "title":       shorts_title,
            "description": shorts_description,
            "tags":        tags + ["Shorts", "Short"],
            "categoryId":  category_id,
            "defaultLanguage": "en",
        },
        "status": {
            "privacyStatus":           privacy,
            "selfDeclaredMadeForKids": False,
            "madeForKids":             False,
        },
    }

    # Kanal ID varsa ekle
    if channel_id and not channel_id.startswith("UC_FILL"):
        body["snippet"]["channelId"] = channel_id

    media = MediaFileUpload(
        video_path,
        mimetype="video/mp4",
        resumable=True,
        chunksize=1024 * 1024 * 5,
    )

    print(f"[YouTube] '{shorts_title}' yükleniyor → kanal: {channel_key} ({channel_id or 'varsayılan'})")

    request  = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response = None
    retry    = 0

    while response is None:
        try:
            status, response = request.next_chunk()
            if status:
                print(f"[YouTube] Yükleniyor... %{int(status.progress() * 100)}")
        except HttpError as e:
            if e.resp.status in (500, 502, 503, 504) and retry < 5:
                retry += 1
                time.sleep(2 ** retry)
            else:
                raise

    video_id = response["id"]
    url      = f"https://youtube.com/shorts/{video_id}"
    print(f"[YouTube] Yüklendi: {url}")

    if thumbnail_path and Path(thumbnail_path).exists():
        try:
            youtube.thumbnails().set(
                videoId=video_id,
                media_body=MediaFileUpload(thumbnail_path, mimetype="image/jpeg")
            ).execute()
        except HttpError:
            pass

    return {"video_id": video_id, "url": url}


def check_credentials() -> tuple[bool, str]:
    """OAuth credentials'ın geçerli olup olmadığını test eder.
    Returns: (ok, hata_mesaji)
    """
    client_id     = _get_env("YOUTUBE_CLIENT_ID")
    refresh_token = _get_env("YOUTUBE_REFRESH_TOKEN")

    if not client_id or "YOUR_CLIENT_ID" in client_id:
        return False, "YOUTUBE_CLIENT_ID .env'e girilmemiş"
    if not refresh_token:
        return False, "YOUTUBE_REFRESH_TOKEN eksik — python youtube_auth.py çalıştır"

    try:
        _build_youtube_client()
        return True, ""
    except Exception as e:
        return False, str(e)
