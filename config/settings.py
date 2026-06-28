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

YOUTUBE_CLIENT_ID     = os.getenv("YOUTUBE_CLIENT_ID", "")
YOUTUBE_CLIENT_SECRET = os.getenv("YOUTUBE_CLIENT_SECRET", "")
YOUTUBE_REDIRECT_URI  = os.getenv("YOUTUBE_REDIRECT_URI", "http://localhost:8090")
YOUTUBE_REFRESH_TOKEN = os.getenv("YOUTUBE_REFRESH_TOKEN", "")

# Her kanalın YouTube kanal ID'si (aynı hesap, farklı kanallar)
YOUTUBE_CHANNEL_IDS = {
    "science_culture":  os.getenv("YOUTUBE_CHANNEL_ID_SCIENCE_CULTURE", ""),
    "legal_education":  os.getenv("YOUTUBE_CHANNEL_ID_LEGAL_EDUCATION", ""),
    "psychology_mind":  os.getenv("YOUTUBE_CHANNEL_ID_PSYCHOLOGY_MIND", ""),
    "health_longevity": os.getenv("YOUTUBE_CHANNEL_ID_HEALTH_LONGEVITY", ""),
    "business":         os.getenv("YOUTUBE_CHANNEL_ID_BUSINESS", ""),
}

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID   = os.getenv("TELEGRAM_CHAT_ID", "")

# ── 5 KANAL TANIMI ───────────────────────────────────────
CHANNELS = {
    "science_culture": {
        "name": "SciCultureShorts",
        "niche": "science and culture",
        "keywords": ["science facts", "history facts", "space discoveries",
                     "ancient civilizations", "psychology facts", "mind blowing science"],
        "tts_voice": "en-US-GuyNeural",
        "tts_speed": "+15%",
        "style_prompt": "curious scientist sharing mind-blowing facts",
        "hook_style": "shocking statistic",
        "target_duration": 55,
        "youtube_channel_id": "UC_FILL_ME",
        "oauth_token_file": "tokens/science_token.json",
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
    "psychology_mind": {
        "name": "MindShorts",
        "niche": "psychology and mind",
        "keywords": ["psychology facts", "human behavior", "mind tricks",
                     "cognitive biases", "emotional intelligence", "subconscious mind"],
        "tts_voice": "en-US-BrianNeural",
        "tts_speed": "+15%",
        "style_prompt": "psychologist explaining fascinating human behavior",
        "hook_style": "surprising science",
        "target_duration": 55,
        "youtube_channel_id": "UC_FILL_ME",
        "oauth_token_file": "tokens/psychology_token.json",
    },
    "health_longevity": {
        "name": "HealthShorts",
        "niche": "health and lifestyle",
        "keywords": ["healthy habits", "lifestyle tips", "sleep optimization",
                     "nutrition advice", "fitness motivation", "wellness routine"],
        "tts_voice": "en-US-JennyNeural",
        "tts_speed": "+10%",
        "style_prompt": "health and lifestyle coach sharing practical tips",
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
