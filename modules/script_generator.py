"""
Modül 1: Script Üretici
Claude API kullanarak niş + trend'e göre 60 saniyelik Shorts script üretir
"""

import anthropic
import json
import re
from config.settings import ANTHROPIC_API_KEY

client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)


def generate_script(channel_cfg: dict, topic: str) -> dict:
    """
    Verilen kanal konfigürasyonu ve konu için Shorts scripti üretir.

    Returns:
        {
            "title": "...",         # YouTube başlığı (max 100 karakter)
            "hook": "...",          # İlk 3 saniye — izleyiciyi yakalar
            "body": "...",          # Ana içerik (3-50. saniye)
            "cta": "...",           # Call to action (son 5 saniye)
            "full_script": "...",   # TTS için tam metin
            "tags": [...],          # YouTube etiketleri
            "description": "...",   # Video açıklaması
        }
    """

    niche         = channel_cfg["niche"]
    hook_style    = channel_cfg["hook_style"]
    style_prompt  = channel_cfg["style_prompt"]
    duration      = channel_cfg["target_duration"]

    prompt = f"""You are a viral YouTube Shorts scriptwriter specializing in {niche}.

Create a {duration}-second script about: "{topic}"

STRICT RULES:
- Hook (first 3 seconds): Use "{hook_style}" format. Must be irresistible. No "In this video..."
- Body: 3-5 punchy sentences. Each sentence = new line. Simple words, powerful ideas.
- CTA: "Follow for more [niche] tips" or similar. 1 sentence.
- Reading pace: ~2.5 words per second = {int(duration * 2.5)} words total MAX
- Style: {style_prompt}
- Language: English only
- NO emojis in script (they break TTS)

Respond ONLY with this JSON (no markdown, no explanation):
{{
  "title": "YouTube title under 80 chars, curiosity-inducing, includes main keyword",
  "hook": "First 3 seconds of speech only",
  "body": "Main content, sentences separated by newlines",
  "cta": "Final call to action",
  "full_script": "Complete script: hook + body + cta combined, natural speech flow",
  "tags": ["tag1", "tag2", "tag3", "tag4", "tag5", "tag6", "tag7"],
  "description": "2-3 sentence video description with keywords, ends with subscribe nudge"
}}"""

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1000,
        messages=[{"role": "user", "content": prompt}]
    )

    raw = response.content[0].text.strip()

    # JSON bloğunu temizle (bazen ```json sarmalı gelir)
    raw = re.sub(r"^```json\s*|\s*```$", "", raw, flags=re.MULTILINE).strip()

    try:
        script = json.loads(raw)
    except json.JSONDecodeError:
        # Fallback: basit bir script döndür
        script = {
            "title": f"{topic} - You Need To Know This",
            "hook": f"Most people don't know this about {topic}.",
            "body": f"Here's what experts say about {topic}.\nThis changes everything.\nPay attention to this.",
            "cta": "Follow for more tips like this.",
            "full_script": f"Most people don't know this about {topic}. Here's what experts say. This changes everything. Follow for more tips.",
            "tags": [topic, niche, "shorts", "tips", "learn", "education", "viral"],
            "description": f"Learn everything about {topic}. Subscribe for daily {niche} tips."
        }

    return script


def estimate_duration(text: str, words_per_second: float = 2.5) -> float:
    """Script'in yaklaşık kaç saniye süreceğini hesaplar"""
    word_count = len(text.split())
    return word_count / words_per_second


if __name__ == "__main__":
    # Test
    test_channel = {
        "niche": "personal finance and investing",
        "hook_style": "shocking statistic",
        "style_prompt": "financial advisor explaining clearly",
        "target_duration": 55,
    }
    result = generate_script(test_channel, "credit card interest rates")
    print(json.dumps(result, indent=2))
    print(f"\nEstimated duration: {estimate_duration(result['full_script']):.1f} seconds")
