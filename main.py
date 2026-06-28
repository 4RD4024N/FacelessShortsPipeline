"""
Ana Orkestrator
Tum modulleri sirayla calistirir: Trend -> Script -> Ses -> Video -> Upload
Her gun 06:00'da APScheduler ile tetiklenir
"""

import os
import sys
import time
import logging
from datetime import datetime
from pathlib import Path

# Windows cp1254 encoding fix - emoji yerine ASCII karakterler
import sys
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# Proje kokunu Python path'e ekle
sys.path.insert(0, str(Path(__file__).parent))

from config.settings import CHANNELS, SCHEDULE, PATHS
from modules.trend_researcher  import get_best_topic
from modules.script_generator  import generate_script, estimate_duration, pick_topic
from modules.audio_generator   import generate_audio, get_audio_duration
from modules.video_producer    import (
    fetch_pexels_videos, script_to_srt,
    render_shorts_video, create_thumbnail
)
from modules.youtube_uploader  import upload_video, check_credentials

# -- LOGGING --
Path(PATHS["logs"]).mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(f"{PATHS['logs']}/pipeline.log", encoding="utf-8"),
        logging.StreamHandler(stream=sys.stdout)
    ]
)
log = logging.getLogger(__name__)


# -- TEK KANAL PIPELINE --

def run_channel_pipeline(channel_key: str, channel_cfg: dict) -> dict | None:
    """
    Bir kanal icin tam pipeline'i calistirir.
    Returns: {video_path, thumbnail_path, script} veya None (hata)
    """
    channel_name = channel_cfg["name"]
    ts     = datetime.now().strftime("%Y%m%d_%H%M%S")
    prefix = f"{channel_key}_{ts}"

    log.info("=" * 50)
    log.info(f"Kanal: {channel_name} ({channel_key})")

    try:
        # ADIM 1: KONU SEÇİMİ
        log.info("Adim 1/6: Konu seciliyor...")
        topic = channel_cfg.pop("_custom_topic", None) or get_best_topic(channel_key, channel_cfg) or pick_topic(channel_cfg)
        log.info(f"  Konu: {topic}")

        # ADIM 2: SCRIPT
        log.info("Adim 2/6: Script uretiliyor (Claude API)...")
        script = generate_script(channel_cfg, topic)
        log.info(f"  Baslik: {script['title']}")
        log.info(f"  Tahmini sure: {estimate_duration(script['full_script']):.1f}s")

        # ADIM 3: SES (EDGE TTS)
        log.info("Adim 3/6: Ses uretiliyor (Edge TTS)...")
        audio_filename = f"{prefix}_audio.mp3"
        audio_path = generate_audio(
            text=script["full_script"],
            voice=channel_cfg["tts_voice"],
            speed=channel_cfg["tts_speed"],
            output_filename=audio_filename
        )
        audio_duration = get_audio_duration(audio_path)
        log.info(f"  Ses suresi: {audio_duration:.1f}s")

        # Shorts limiti kontrol (max 60 saniye)
        if audio_duration > 60:
            log.warning(f"  Uyari: Ses {audio_duration:.1f}s, 60s limitini asiyor. Hiz artirilacak.")
            audio_path = generate_audio(
                text=script["full_script"],
                voice=channel_cfg["tts_voice"],
                speed="+30%",
                output_filename=f"{prefix}_audio_fast.mp3"
            )
            audio_duration = get_audio_duration(audio_path)
            log.info(f"  Yeni ses suresi: {audio_duration:.1f}s")

        # ADIM 4: ARKA PLAN VIDEO
        log.info("Adim 4/6: Pexels'tan arka plan videolar indiriliyor...")
        video_keyword  = _get_video_keyword(channel_cfg["niche"], topic)
        bg_video_paths = fetch_pexels_videos(video_keyword, prefix, need_duration=audio_duration)

        if not bg_video_paths:
            log.warning("  Pexels video bulunamadi, alternatif keyword deneniyor...")
            bg_video_paths = fetch_pexels_videos(
                channel_cfg["keywords"][0], f"{prefix}_alt", need_duration=audio_duration
            )

        if not bg_video_paths:
            log.error("  Arka plan video indirilemedi, kanal atlaniyor")
            return None

        log.info(f"  {len(bg_video_paths)} klip indirildi")

        # ADIM 5: ALTYAZI
        log.info("Adim 5/6: SRT altyazi uretiliyor...")
        srt_path = f"{PATHS['video']}/{prefix}.srt"
        script_to_srt(script["full_script"], audio_duration, srt_path)

        # ADIM 6: VIDEO RENDER
        log.info("Adim 6/6: Video render ediliyor (FFmpeg)...")
        final_video_path = render_shorts_video(
            background_video=bg_video_paths,
            audio_path=audio_path,
            srt_path=srt_path,
            output_filename=f"{prefix}_final.mp4",
            duration=min(audio_duration, 59.5)
        )

        # THUMBNAIL
        log.info("Thumbnail uretiliyor...")
        thumbnail_path = create_thumbnail(
            title=script["title"],
            background_path=None,
            output_filename=f"{prefix}_thumb.jpg"
        )

        log.info(f"[OK] {channel_name} pipeline tamamlandi!")
        log.info(f"   Video: {final_video_path}")

        # ADIM 7: YOUTUBE UPLOAD
        youtube_url = None
        cred_ok, cred_err = check_credentials()
        if cred_ok:
            log.info("Adim 7/7: YouTube'a yukleniyor...")
            try:
                result = upload_video(
                    channel_key=channel_key,
                    video_path=final_video_path,
                    title=script["title"],
                    description=script["description"],
                    tags=script.get("tags", []),
                    thumbnail_path=thumbnail_path,
                )
                youtube_url = result["url"]
                log.info(f"   YouTube: {youtube_url}")
            except Exception as e:
                log.error(f"   YouTube yukleme hatasi: {e}")
        else:
            log.warning(f"   YouTube yukleme atlandi: {cred_err}")

        return {
            "channel_key":    channel_key,
            "channel_name":   channel_name,
            "topic":          topic,
            "script":         script,
            "video_path":     final_video_path,
            "thumbnail_path": thumbnail_path,
            "audio_duration": audio_duration,
            "youtube_url":    youtube_url,
        }

    except Exception as e:
        log.error(f"[HATA] {channel_name} pipeline hatasi: {e}", exc_info=True)
        return None


def _get_video_keyword(niche: str, topic: str) -> str:
    niche_video_map = {
        "personal finance":  "money office professional",
        "legal":             "law court professional",
        "ai tools":          "technology computer future",
        "health":            "healthy lifestyle nature",
        "business":          "business meeting success",
    }
    for key, keyword in niche_video_map.items():
        if key in niche.lower():
            return keyword
    return "professional background abstract"


# -- GUNLUK TAM RUN --

def run_daily_pipeline():
    log.info("[START] Gunluk pipeline baslatildi")
    log.info(f"   Tarih: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    log.info(f"   Kanal sayisi: {len(CHANNELS)}")

    results     = []
    gap_seconds = SCHEDULE["upload_gap_minutes"] * 60

    for i, (channel_key, channel_cfg) in enumerate(CHANNELS.items()):
        result = run_channel_pipeline(channel_key, channel_cfg)
        if result:
            results.append(result)

        if i < len(CHANNELS) - 1:
            log.info(f"[BEKLEME] Sonraki kanal icin {SCHEDULE['upload_gap_minutes']} dakika bekleniyor...")
            time.sleep(gap_seconds)

    log.info("=" * 50)
    log.info("[OZET] Gunluk Pipeline Ozeti")
    log.info(f"   Basarili: {len(results)}/{len(CHANNELS)} kanal")
    for r in results:
        log.info(f"   [OK] {r['channel_name']}: {r['topic'][:50]}")

    return results


# -- ZAMANLAYICI --

def start_scheduler():
    from apscheduler.schedulers.blocking import BlockingScheduler

    scheduler = BlockingScheduler()
    run_hour  = SCHEDULE["daily_run_hour"]

    scheduler.add_job(
        run_daily_pipeline,
        "cron",
        hour=run_hour,
        minute=0,
        id="daily_shorts_pipeline",
        name="Daily Shorts Pipeline"
    )

    log.info(f"[SCHEDULE] Zamanlayici baslatildi - Her gun saat {run_hour:02d}:00'de calisacak")
    log.info("   Durdurmak icin Ctrl+C")

    try:
        scheduler.start()
    except KeyboardInterrupt:
        log.info("Zamanlayici durduruldu")


# -- GIRIS NOKTASI --

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Shorts Pipeline Orkestratoru")
    parser.add_argument(
        "--mode",
        choices=["run_now", "schedule", "single"],
        default="run_now",
        help="run_now: hemen calistir | schedule: zamanlayici baslat | single: tek kanal"
    )
    parser.add_argument("--channel", help="single modda kullanilacak kanal key")
    args = parser.parse_args()

    if args.mode == "run_now":
        run_daily_pipeline()

    elif args.mode == "schedule":
        start_scheduler()

    elif args.mode == "single":
        if not args.channel:
            print("Hata: --channel parametresi gerekli")
            print(f"Mevcut kanallar: {list(CHANNELS.keys())}")
            sys.exit(1)
        if args.channel not in CHANNELS:
            print(f"Hata: '{args.channel}' kanali bulunamadi")
            sys.exit(1)
        run_channel_pipeline(args.channel, CHANNELS[args.channel])
