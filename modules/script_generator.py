"""
Modül 1: Script Üretici
Claude API kullanarak niş + trend'e göre 60 saniyelik Shorts script üretir.
Model: claude-haiku-4-5 (hızlı, ekonomik)
"""

import anthropic
import json
import re
from config.settings import ANTHROPIC_API_KEY

client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

MODEL = "claude-haiku-4-5-20251001"


def pick_topic(channel_cfg: dict) -> str:
    """
    Claude'un kanalın nişine göre özgün, derin bir konu seçmesini sağlar.
    Trend araştırması başarısız olduğunda veya manual topic girilmediğinde kullanılır.
    """
    niche = channel_cfg["niche"]

    prompt = f"""You are a YouTube Shorts content strategist specializing in {niche}.

Pick ONE specific, niche, and fascinating topic for a Short.

Rules:
- Avoid generic or overused topics (no "10 facts about X", no surface-level stuff)
- Go deep and specific: obscure history, counterintuitive science, specific psychological phenomena, little-known cultural facts
- The topic should make someone stop scrolling and say "I never knew that"
- Return ONLY the topic as a plain sentence, nothing else. No explanation, no quotes.

Examples of GOOD topics:
- "The Dunning-Kruger effect and why experts doubt themselves more than beginners"
- "Why ancient Romans used urine as toothpaste and it actually worked"
- "The Stanford Prison Experiment was faked and nobody talks about it"

Examples of BAD topics:
- "Interesting psychology facts"
- "Amazing science discoveries"
- "History you didn't know"

Niche: {niche}
Topic:"""

    response = client.messages.create(
        model=MODEL,
        max_tokens=100,
        messages=[{"role": "user", "content": prompt}]
    )
    return response.content[0].text.strip()


def generate_script(channel_cfg: dict, topic: str) -> dict:
    """
    Verilen kanal konfigürasyonu ve konu için Shorts scripti üretir.
    Claude hem scripti hem de en uygun keyword/tag'leri seçer.

    Returns:
        {
            "title": "...",
            "hook": "...",
            "body": "...",
            "cta": "...",
            "full_script": "...",
            "tags": [...],
            "description": "...",
        }
    """
    niche        = channel_cfg["niche"]
    hook_style   = channel_cfg["hook_style"]
    style_prompt = channel_cfg["style_prompt"]
    duration     = channel_cfg["target_duration"]

    prompt = f"""You are a viral YouTube Shorts scriptwriter specializing in {niche}.

Topic: "{topic}"

Your job is to create a {duration}-second script that goes DEEP on this topic — not surface level.
Teach something genuinely surprising, counterintuitive, or little-known. The viewer should learn something real.

STRICT RULES:
- Hook (first 3 seconds): Use "{hook_style}" style. Grab attention immediately. No "In this video..."
- Body: 3-5 sentences. Each = a new idea or surprising detail. Go specific, not generic.
- CTA: One natural sentence. Example: "Follow for more {niche} content like this."
- Reading pace: ~2.5 words/second = {int(duration * 2.5)} words MAX total
- Style: {style_prompt}
- Language: English only
- NO emojis (breaks TTS)
- Tags: Pick the most relevant and searchable tags yourself based on the topic — do not use generic filler tags

Respond ONLY with this JSON (no markdown, no explanation):
{{
  "title": "Specific, curiosity-inducing YouTube title under 80 chars with main keyword",
  "hook": "First 3 seconds of speech only",
  "body": "Main content — specific facts, sentences separated by newlines",
  "cta": "Final call to action",
  "full_script": "Complete script: hook + body + cta in natural speech flow",
  "tags": ["specific_tag1", "specific_tag2", "specific_tag3", "specific_tag4", "specific_tag5", "specific_tag6", "specific_tag7"],
  "description": "2-3 sentence description with specific keywords from the topic. Ends with subscribe nudge."
}}"""

    response = client.messages.create(
        model=MODEL,
        max_tokens=1000,
        messages=[{"role": "user", "content": prompt}]
    )

    raw = response.content[0].text.strip()
    raw = re.sub(r"^```json\s*|\s*```$", "", raw, flags=re.MULTILINE).strip()

    try:
        script = json.loads(raw)
    except json.JSONDecodeError:
        script = {
            "title": f"{topic} - The Truth Nobody Tells You",
            "hook": f"Here's something about {topic} that will change how you see the world.",
            "body": f"Most people never learn this.\nBut the research says something completely different.\nAnd once you know this, you can't unsee it.",
            "cta": f"Follow for more deep {niche} content.",
            "full_script": f"Here's something about {topic} that will change how you see the world. Most people never learn this. But the research says something completely different. And once you know this, you can't unsee it. Follow for more deep {niche} content.",
            "tags": [niche, topic[:30], "shorts", "facts", "deepdive", "education", "mindblown"],
            "description": f"Deep dive into {topic}. {niche.capitalize()} content that goes beyond the surface. Subscribe for more."
        }

    return script


def estimate_duration(text: str, words_per_second: float = 2.5) -> float:
    """Script'in yaklaşık kaç saniye süreceğini hesaplar."""
    return len(text.split()) / words_per_second
