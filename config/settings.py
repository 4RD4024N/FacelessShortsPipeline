"""
Shorts Pipeline - Merkezi Konfigürasyon
Tüm hassas değerler .env dosyasından okunur.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")

# ── API ANAHTARLARI ──────────────────────────────────────
ANTHROPIC_API_KEY = os.environ["ANTHROPIC_API_KEY"]
PEXELS_API_KEY    = os.environ["PEXELS_API_KEY"]

YOUTUBE_REDIRECT_URI = os.getenv("YOUTUBE_REDIRECT_URI", "http://localhost:8080")

# Her kanal kendi client ID / secret / refresh token'ına sahip
YOUTUBE_CREDENTIALS = {
    "personal_finance": {
        "client_id":     os.getenv("YOUTUBE_CLIENT_ID_PERSONAL_FINANCE", ""),
        "client_secret": os.getenv("YOUTUBE_CLIENT_SECRET_PERSONAL_FINANCE", ""),
        "refresh_token": os.getenv("YOUTUBE_REFRESH_TOKEN_PERSONAL_FINANCE", ""),
    },
    "legal_education": {
        "client_id":     os.getenv("YOUTUBE_CLIENT_ID_LEGAL_EDUCATION", ""),
        "client_secret": os.getenv("YOUTUBE_CLIENT_SECRET_LEGAL_EDUCATION", ""),
        "refresh_token": os.getenv("YOUTUBE_REFRESH_TOKEN_LEGAL_EDUCATION", ""),
    },
    "ai_tools": {
        "client_id":     os.getenv("YOUTUBE_CLIENT_ID_AI_TOOLS", ""),
        "client_secret": os.getenv("YOUTUBE_CLIENT_SECRET_AI_TOOLS", ""),
        "refresh_token": os.getenv("YOUTUBE_REFRESH_TOKEN_AI_TOOLS", ""),
    },
    "health_longevity": {
        "client_id":     os.getenv("YOUTUBE_CLIENT_ID_HEALTH_LONGEVITY", ""),
        "client_secret": os.getenv("YOUTUBE_CLIENT_SECRET_HEALTH_LONGEVITY", ""),
        "refresh_token": os.getenv("YOUTUBE_REFRESH_TOKEN_HEALTH_LONGEVITY", ""),
    },
    "business": {
        "client_id":     os.getenv("YOUTUBE_CLIENT_ID_BUSINESS", ""),
        "client_secret": os.getenv("YOUTUBE_CLIENT_SECRET_BUSINESS", ""),
        "refresh_token": os.getenv("YOUTUBE_REFRESH_TOKEN_BUSINESS", ""),
    },
}

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID   = os.getenv("TELEGRAM_CHAT_ID", "")

# ── 5 KANAL TANIMI ───────────────────────────────────────
CHANNELS = {
    "personal_finance": {
        "name": "WealthShorts",
        "niche": "personal finance and investing",
        "keywords": ["budgeting tips", "investing basics", "credit card hacks",
                     "saving money", "passive income", "stock market beginner"],
        "tts_voice": "en-US-GuyNeural",
        "tts_speed": "+15%",
        "style_prompt": "financial advisor explaining clearly",
        "hook_style": "shocking statistic",
        "target_duration": 55,
        "youtube_channel_id": "UC_FILL_ME",
        "oauth_token_file": "tokens/finance_token.json",
    },
    "legal_education": {
        "name": "LawShorts",
        "niche": "legal rights and law education",
        "keywords": ["know your rights", "employment law", "tenant rights",
                     "immigration tips", "small claims court", "legal advice"],
        "tts_voice": "en-US-AriaNeural",
        "tts_speed": "+10%",
        "style_prompt": "lawyer explaining in simple terms",
        "hook_style": "common mistake",
        "target_duration": 55,
        "youtube_channel_id": "UC_FILL_ME",
        "oauth_token_file": "tokens/legal_token.json",
    },
    "ai_tools": {
        "name": "AIShorts",
        "niche": "AI tools and productivity",
        "keywords": ["best AI tools", "ChatGPT tips", "AI productivity hack",
                     "automation tools", "free AI tools", "AI for work"],
        "tts_voice": "en-US-BrianNeural",
        "tts_speed": "+20%",
        "style_prompt": "tech enthusiast showing cool tools",
        "hook_style": "before after",
        "target_duration": 50,
        "youtube_channel_id": "UC_FILL_ME",
        "oauth_token_file": "tokens/ai_token.json",
    },
    "health_longevity": {
        "name": "HealthShorts",
        "niche": "health and longevity science",
        "keywords": ["longevity tips", "sleep optimization", "nutrition science",
                     "anti aging foods", "exercise science", "gut health"],
        "tts_voice": "en-US-JennyNeural",
        "tts_speed": "+10%",
        "style_prompt": "health researcher sharing key findings",
        "hook_style": "surprising science",
        "target_duration": 55,
        "youtube_channel_id": "UC_FILL_ME",
        "oauth_token_file": "tokens/health_token.json",
    },
    "business": {
        "name": "BizShorts",
        "niche": "business and entrepreneurship",
        "keywords": ["startup story", "business lesson", "entrepreneur mindset",
                     "side hustle ideas", "business failure lesson", "CEO habits"],
        "tts_voice": "en-US-EricNeural",
        "tts_speed": "+15%",
        "style_prompt": "successful entrepreneur sharing hard lessons",
        "hook_style": "story hook",
        "target_duration": 58,
        "youtube_channel_id": "UC_FILL_ME",
        "oauth_token_file": "tokens/biz_token.json",
    },
}

# ── VİDEO AYARLARI (Shorts = 9:16) ──────────────────────
VIDEO = {
    "width": 1080,
    "height": 1920,
    "fps": 30,
    "font": "Arial-Bold",
    "subtitle_font_size": 72,
    "subtitle_color": "white",
    "subtitle_stroke_color": "black",
    "subtitle_stroke_width": 3,
    "subtitle_position": ("center", 0.75),
}

# ── ZAMANLAMA ─────────────────────────────────────────────
SCHEDULE = {
    "daily_run_hour": 6,
    "upload_gap_minutes": 30,
}

# ── KLASÖRLER ─────────────────────────────────────────────
PATHS = {
    "audio":     "output/audio",
    "video":     "output/video",
    "thumbnail": "output/thumbnail",
    "logs":      "logs",
}
