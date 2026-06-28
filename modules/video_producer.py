"""
Modül 3: Video Üretici
Pexels'tan stok video indir + moviepy ile ses ve altyazı ekle → Shorts formatı
"""

import os
import re
import math
import requests
import numpy as np
from pathlib import Path
from config.settings import PEXELS_API_KEY, VIDEO, PATHS

# imageio-ffmpeg binary'sini kullan (sistem ffmpeg gerektirmez)
try:
    import imageio_ffmpeg
    os.environ["IMAGEIO_FFMPEG_EXE"] = imageio_ffmpeg.get_ffmpeg_exe()
except Exception:
    pass


# ── STOK VİDEO ───────────────────────────────────────────

def _pick_best_url(video: dict) -> str | None:
    """Bir Pexels video objesinden en iyi HD portrait URL'ini seçer."""
    files = video.get("video_files", [])
    # Önce HD portrait
    for f in files:
        if f.get("quality") == "hd" and f.get("height", 0) > f.get("width", 0):
            return f["link"]
    # Sonra herhangi portrait
    for f in files:
        if f.get("height", 0) > f.get("width", 0):
            return f["link"]
    # Son çare: ilk dosya
    return files[0]["link"] if files else None


def _download_video(url: str, out_path: str):
    with requests.get(url, stream=True, timeout=60) as r:
        r.raise_for_status()
        with open(out_path, "wb") as f:
            for chunk in r.iter_content(chunk_size=1 << 16):
                f.write(chunk)


def fetch_pexels_videos(keyword: str, prefix: str, need_duration: float, max_clips: int = 5) -> list[str]:
    """
    Pexels'tan keyword ile arama yapar, toplam süresi need_duration'ı geçene kadar
    farklı videolar indirir. Her biri ayrı dosyaya kaydedilir.
    Döner: indirilen dosya yolları listesi (boş olabilir)
    """
    headers = {"Authorization": PEXELS_API_KEY}
    out_dir = Path(PATHS["video"]) / "raw"
    out_dir.mkdir(parents=True, exist_ok=True)

    collected_paths = []
    collected_dur   = 0.0
    page = 1

    while collected_dur < need_duration and page <= 3:
        params = {
            "query":       keyword,
            "orientation": "portrait",
            "size":        "medium",
            "per_page":    max_clips,
            "page":        page,
        }
        try:
            resp = requests.get(
                "https://api.pexels.com/videos/search",
                headers=headers, params=params, timeout=15
            )
            resp.raise_for_status()
            videos = resp.json().get("videos", [])
        except Exception as e:
            print(f"[Pexels] Arama hatası (sayfa {page}): {e}")
            break

        if not videos:
            break

        for i, video in enumerate(videos):
            url = _pick_best_url(video)
            if not url:
                continue
            fname    = f"{prefix}_bg{len(collected_paths)}.mp4"
            out_path = str(out_dir / fname)
            try:
                _download_video(url, out_path)
            except Exception as e:
                print(f"[Pexels] İndirme hatası: {e}")
                continue

            # Süreyi ölç
            try:
                from moviepy import VideoFileClip
                clip = VideoFileClip(out_path)
                dur  = clip.duration
                clip.close()
            except Exception:
                dur = video.get("duration", 10)

            collected_paths.append(out_path)
            collected_dur += dur
            print(f"[Pexels] İndirildi: {fname} ({dur:.1f}s) | Toplam: {collected_dur:.1f}s / {need_duration:.1f}s")

            if collected_dur >= need_duration:
                break

        page += 1

    return collected_paths


def fetch_pexels_video(keyword: str, output_filename: str) -> str | None:
    """Geriye dönük uyumluluk için tek video indirir."""
    paths = fetch_pexels_videos(keyword, output_filename.replace(".mp4",""), need_duration=30)
    return paths[0] if paths else None




# ── ALTYAZI (SRT) ────────────────────────────────────────

def script_to_srt(script_text: str, audio_duration: float, output_path: str) -> str:
    """
    Script metnini ve ses süresini kullanarak SRT altyazı dosyası üretir.
    Her satır ~3-4 kelime, okunabilir hızda.
    """
    # Noktalama işaretlerinde böl
    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', script_text) if s.strip()]

    # Cümleleri kısa parçalara (chunk) böl
    chunks = []
    for sentence in sentences:
        words = sentence.split()
        for i in range(0, len(words), 4):
            chunk = " ".join(words[i:i+4])
            if chunk:
                chunks.append(chunk)

    if not chunks:
        return ""

    # Her chunk'a eşit süre ver
    chunk_duration = audio_duration / len(chunks)
    srt_lines = []

    for i, chunk in enumerate(chunks):
        start_sec = i * chunk_duration
        end_sec   = (i + 1) * chunk_duration

        def fmt(s):
            h  = int(s // 3600)
            m  = int((s % 3600) // 60)
            sc = s % 60
            return f"{h:02d}:{m:02d}:{sc:06.3f}".replace(".", ",")

        srt_lines.append(f"{i+1}")
        srt_lines.append(f"{fmt(start_sec)} --> {fmt(end_sec)}")
        srt_lines.append(chunk)
        srt_lines.append("")

    srt_content = "\n".join(srt_lines)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(srt_content)

    return output_path


# ── ANA VİDEO RENDER ─────────────────────────────────────

def _crop_to_portrait(clip, W: int, H: int):
    """Bir VideoFileClip'i 9:16 oranına crop edip W×H'e resize eder."""
    orig_w, orig_h = clip.size
    target_ratio   = W / H

    if orig_w / orig_h > target_ratio:
        new_w = int(orig_h * target_ratio)
        x1    = (orig_w - new_w) // 2
        clip  = clip.cropped(x1=x1, y1=0, x2=x1 + new_w, y2=orig_h)
    else:
        new_h = int(orig_w / target_ratio)
        y1    = (orig_h - new_h) // 2
        clip  = clip.cropped(x1=0, y1=y1, x2=orig_w, y2=y1 + new_h)

    return clip.resized((W, H))


def render_shorts_video(
    background_video: str | list,
    audio_path: str,
    srt_path: str,
    output_filename: str,
    duration: float
) -> str:
    """
    moviepy ile:
    1. Birden fazla arka plan videoyu uç uca ekler, ses süresini doldurur
    2. 9:16 (1080x1920) formatına crop eder
    3. Altyazıları Pillow ile yazar
    4. Sesi ekler ve çıktı verir

    background_video: tek dosya yolu (str) veya dosya yolları listesi
    Returns: çıktı video yolu
    """
    from moviepy import VideoFileClip, AudioFileClip, concatenate_videoclips, CompositeVideoClip

    out_dir  = Path(PATHS["video"]) / "final"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = str(out_dir / output_filename)

    W, H = VIDEO["width"], VIDEO["height"]  # 1080x1920
    fps  = VIDEO["fps"]

    # ── 1. ARKA PLAN: farklı klipleri uç uca ekle ────────
    video_paths = [background_video] if isinstance(background_video, str) else background_video

    segments = []
    total    = 0.0
    for vpath in video_paths:
        if total >= duration:
            break
        clip    = VideoFileClip(vpath)
        clip    = _crop_to_portrait(clip, W, H).with_fps(fps)
        need    = duration - total
        if clip.duration > need:
            clip = clip.subclipped(0, need)
        segments.append(clip)
        total += clip.duration

    # Hâlâ kısa kalırsa son klibi döngüyle tamamla
    if total < duration and segments:
        last = segments[-1]
        while total < duration:
            need  = duration - total
            extra = last.subclipped(0, min(need, last.duration))
            segments.append(extra)
            total += extra.duration

    bg = concatenate_videoclips(segments)
    bg = bg.subclipped(0, duration)
    bg = bg.with_fps(fps)

    # ── 3. ALTYAZI kareler ────────────────────────────────
    subtitle_clips = _build_subtitle_clips(srt_path, W, H, duration)

    # ── 4. KOMPOZİT ───────────────────────────────────────
    layers = [bg] + subtitle_clips
    final  = CompositeVideoClip(layers, size=(W, H))

    # ── 5. SES ────────────────────────────────────────────
    audio  = AudioFileClip(audio_path).subclipped(0, duration)
    final  = final.with_audio(audio)

    # ── 6. YAZAR ──────────────────────────────────────────
    final.write_videofile(
        out_path,
        fps=fps,
        codec="libx264",
        audio_codec="aac",
        preset="fast",
        ffmpeg_params=["-crf", "23", "-movflags", "+faststart"],
        logger=None,
    )

    bg.close()
    audio.close()
    final.close()

    size_mb = os.path.getsize(out_path) / (1024 * 1024)
    print(f"[Video] Render tamamlandı: {output_filename} ({size_mb:.1f} MB)")
    return out_path


def _build_subtitle_clips(srt_path: str, W: int, H: int, max_duration: float):
    """SRT dosyasını okuyup Pillow ile altyazı ImageClip'leri üretir."""
    from moviepy.video.VideoClip import ImageClip
    from PIL import Image, ImageDraw, ImageFont

    if not srt_path or not Path(srt_path).exists():
        return []

    entries = _parse_srt(srt_path)
    clips   = []

    try:
        font = ImageFont.truetype("arial.ttf", 60)
    except Exception:
        try:
            font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 60)
        except Exception:
            font = ImageFont.load_default()

    for start, end, text in entries:
        if start >= max_duration:
            break
        end = min(end, max_duration)

        # Şeffaf RGBA canvas
        img  = Image.new("RGBA", (W, 300), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        # Gölge + metin
        bbox = draw.textbbox((0, 0), text, font=font)
        tw   = bbox[2] - bbox[0]
        x    = (W - tw) // 2
        y    = 30
        draw.text((x + 3, y + 3), text, font=font, fill=(0, 0, 0, 200))   # gölge
        draw.text((x, y),         text, font=font, fill=(255, 255, 255, 255))  # metin

        arr  = np.array(img)
        clip = (
            ImageClip(arr, duration=end - start)
            .with_start(start)
            .with_position(("center", int(H * 0.72)))
        )
        clips.append(clip)

    return clips


def _parse_srt(srt_path: str):
    """SRT dosyasını [(start_s, end_s, text), ...] listesine çevirir."""
    content = Path(srt_path).read_text(encoding="utf-8", errors="replace")
    blocks  = content.strip().split("\n\n")
    entries = []

    for block in blocks:
        lines = block.strip().splitlines()
        if len(lines) < 3:
            continue
        try:
            times = lines[1].split(" --> ")
            start = _srt_time(times[0].strip())
            end   = _srt_time(times[1].strip())
            text  = " ".join(lines[2:])
            entries.append((start, end, text))
        except Exception:
            continue

    return entries


def _srt_time(t: str) -> float:
    t = t.replace(",", ".")
    h, m, s = t.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


# ── THUMBNAIL ─────────────────────────────────────────────

def create_thumbnail(title: str, background_path: str | None, output_filename: str) -> str:
    """
    Pillow ile thumbnail üretir:
    - Arka plan: video'dan frame veya düz renk
    - Başlık metni: büyük, kontrast, merkez
    """
    from PIL import Image, ImageDraw, ImageFont
    import textwrap

    out_dir  = Path(PATHS["thumbnail"])
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = str(out_dir / output_filename)

    # Arka plan
    if background_path and os.path.exists(background_path):
        img = Image.open(background_path).convert("RGB")
        img = img.resize((1280, 720), Image.LANCZOS)
        # Hafif karartma
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 120))
        img     = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    else:
        # Gradyan benzeri düz arka plan
        img = Image.new("RGB", (1280, 720), (15, 15, 40))

    draw = ImageDraw.Draw(img)

    # Metin
    try:
        font_big  = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 80)
        font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 40)
    except Exception:
        font_big  = ImageFont.load_default()
        font_small = font_big

    # Başlığı sar
    wrapped = textwrap.fill(title, width=20)
    lines   = wrapped.upper().split("\n")

    total_h = len(lines) * 90
    y_start = (720 - total_h) // 2

    for i, line in enumerate(lines):
        bbox = draw.textbbox((0, 0), line, font=font_big)
        w    = bbox[2] - bbox[0]
        x    = (1280 - w) // 2
        y    = y_start + i * 90

        # Gölge
        draw.text((x+3, y+3), line, font=font_big, fill=(0, 0, 0))
        # Ana metin
        draw.text((x, y), line, font=font_big, fill=(255, 230, 0))

    img.save(out_path, "JPEG", quality=95)
    print(f"[Thumbnail] Üretildi: {output_filename}")
    return out_path


if __name__ == "__main__":
    # Hızlı test
    result = fetch_pexels_video("money finance", "test_bg.mp4")
    print(f"İndirilen video: {result}")
