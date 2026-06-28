"""
Modül 2: Ses Üretici (Edge TTS)
Microsoft Edge TTS API — tamamen ücretsiz, 300+ ses
"""

import asyncio
import edge_tts
import os
from pathlib import Path
from config.settings import PATHS


async def _generate_audio_async(text: str, voice: str, speed: str, output_path: str):
    """
    Asenkron Edge TTS çağrısı.
    NOT: Edge TTS, Microsoft sunucularına (speech.platform.bing.com) bağlanır.
    Sandbox/kısıtlı ağlarda çalışmaz — VPS veya local bilgisayarda sorunsuz çalışır.
    """
    communicate = edge_tts.Communicate(text, voice, rate=speed)
    await communicate.save(output_path)


def generate_audio(
    text: str,
    voice: str,
    speed: str,
    output_filename: str
) -> str:
    """
    Edge TTS ile ses dosyası üretir.

    Args:
        text:            TTS'e verilecek metin
        voice:           Edge TTS ses adı (örn: "en-US-GuyNeural")
        speed:           Hız ayarı (örn: "+15%", "-10%", "+0%")
        output_filename: Dosya adı (.mp3)

    Returns:
        Üretilen dosyanın tam yolu
    """
    output_dir  = Path(PATHS["audio"])
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = str(output_dir / output_filename)

    asyncio.run(_generate_audio_async(text, voice, speed, output_path))

    size_kb = os.path.getsize(output_path) / 1024
    print(f"[TTS] Ses üretildi: {output_filename} ({size_kb:.1f} KB) | Ses: {voice} | Hız: {speed}")
    return output_path


def get_audio_duration(audio_path: str) -> float:
    """Ses dosyasının süresini saniye cinsinden döndürür"""
    try:
        from moviepy import AudioFileClip
        clip = AudioFileClip(audio_path)
        duration = clip.duration
        clip.close()
        return duration
    except Exception:
        # Fallback: dosya boyutuna göre tahmin (~1 dakika = ~600KB mp3)
        size_bytes = os.path.getsize(audio_path)
        return (size_bytes / 600_000) * 60


# ── MEVCUT SESLER (en iyi İngilizce sesler) ──────────────
RECOMMENDED_VOICES = {
    # Erkek sesler
    "en-US-GuyNeural":    "Güvenilir, otoriter (Finance için ideal)",
    "en-US-BrianNeural":  "Genç, enerjik (AI Tools için ideal)",
    "en-US-EricNeural":   "Özgüvenli, motivasyonel (Business için ideal)",
    "en-US-ChristopherNeural": "Profesyonel, sakin",
    # Kadın sesler
    "en-US-AriaNeural":   "Güven veren, net (Legal için ideal)",
    "en-US-JennyNeural":  "Sıcak, samimi (Health için ideal)",
    "en-US-SaraNeural":   "Enerjik, genç",
    "en-US-NancyNeural":  "Profesyonel, olgun",
}


async def list_voices():
    """Tüm kullanılabilir sesleri listeler"""
    voices = await edge_tts.list_voices()
    en_voices = [v for v in voices if v["Locale"].startswith("en-")]
    for v in en_voices:
        print(f'{v["ShortName"]:<35} {v["Gender"]:<8} {v["Locale"]}')


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "list":
        asyncio.run(list_voices())
    else:
        # Test: kısa bir ses üret
        test_text = (
            "Did you know that 78 percent of Americans live paycheck to paycheck? "
            "Here are three simple steps to break that cycle for good. "
            "First, automate your savings on payday. "
            "Second, cut one subscription you haven't used this month. "
            "Third, put any extra income directly into a high yield savings account. "
            "Follow for daily money tips that actually work."
        )
        path = generate_audio(
            text=test_text,
            voice="en-US-GuyNeural",
            speed="+15%",
            output_filename="test_finance.mp3"
        )
        duration = get_audio_duration(path)
        print(f"Ses süresi: {duration:.1f} saniye")
