"""
Modül 4: Trend Araştırma
pytrends + RSS feed ile her kanal için günlük trending topic bulur
"""

import random
import time
import requests
from datetime import datetime

try:
    from pytrends.request import TrendReq
    PYTRENDS_OK = True
except ImportError:
    PYTRENDS_OK = False


def get_trending_topic(channel_cfg: dict) -> str:
    """
    Kanal nişine göre trending topic döndürür.
    1. pytrends Google Trends dener
    2. Başarısız olursa keyword listesinden rastgele seçer
    """
    keywords = channel_cfg["keywords"]
    niche    = channel_cfg["niche"]

    if PYTRENDS_OK:
        topic = _try_google_trends(keywords, niche)
        if topic:
            return topic

    # Fallback: keyword listesinden rastgele seç
    # (Aynı keyword tekrar seçilmemesi için basit karıştırma)
    shuffled = keywords.copy()
    random.shuffle(shuffled)
    topic = shuffled[0]
    print(f"[Trends] Fallback keyword kullanıldı: '{topic}'")
    return topic


def _try_google_trends(keywords: list, niche: str) -> str | None:
    """pytrends ile trending topic dener"""
    try:
        pt = TrendReq(hl="en-US", tz=360, timeout=(10, 25))

        # Anahtar kelimeleri gruplar halinde sorgula (max 5 per request)
        pt.build_payload(keywords[:5], cat=0, timeframe="now 7-d", geo="US")
        interest_df = pt.interest_over_time()

        if interest_df.empty:
            return None

        # Son 7 günde en fazla ilgi gören keyword
        avg_interest = interest_df.drop(columns=["isPartial"], errors="ignore").mean()
        top_keyword  = avg_interest.idxmax()

        print(f"[Trends] Google Trends top keyword: '{top_keyword}' (niche: {niche})")
        return top_keyword

    except Exception as e:
        print(f"[Trends] pytrends hatası: {e}")
        return None


def get_rss_topics(rss_url: str, max_items: int = 5) -> list[str]:
    """
    RSS feed'den güncel başlıkları çeker.
    Finance/News kanalları için kullanışlı.
    """
    try:
        resp  = requests.get(rss_url, timeout=10)
        items = []

        import xml.etree.ElementTree as ET
        root = ET.fromstring(resp.content)

        for item in root.iter("item"):
            title = item.find("title")
            if title is not None and title.text:
                items.append(title.text.strip())
            if len(items) >= max_items:
                break

        return items

    except Exception as e:
        print(f"[RSS] Hata ({rss_url}): {e}")
        return []


# Her kanal için RSS kaynakları
NICHE_RSS_FEEDS = {
    "personal_finance": [
        "https://feeds.feedburner.com/TheSimpleDollar",
        "https://www.reddit.com/r/personalfinance/top/.rss?t=day",
    ],
    "legal_education": [
        "https://feeds.findlaw.com/FindLawLegalNews",
        "https://www.reddit.com/r/legaladvice/top/.rss?t=day",
    ],
    "ai_tools": [
        "https://feeds.feedburner.com/venturebeat/SZYF",
        "https://www.reddit.com/r/artificial/top/.rss?t=day",
    ],
    "health_longevity": [
        "https://www.reddit.com/r/longevity/top/.rss?t=day",
        "https://feeds.medicalnewstoday.com/medicalnewstoday",
    ],
    "business": [
        "https://feeds.feedburner.com/entrepreneur/latest",
        "https://www.reddit.com/r/entrepreneur/top/.rss?t=day",
    ],
}


def get_best_topic(channel_key: str, channel_cfg: dict) -> str:
    """
    RSS + Trends kombinasyonuyla en iyi konuyu bulur.
    """
    # RSS'den başlık dene
    rss_feeds = NICHE_RSS_FEEDS.get(channel_key, [])
    for feed_url in rss_feeds:
        headlines = get_rss_topics(feed_url, max_items=3)
        if headlines:
            # İlk uygun başlığı döndür
            topic = headlines[0]
            print(f"[RSS] Konu bulundu: '{topic[:60]}...'")
            return topic[:80]  # Çok uzun olmasın

    # RSS çalışmadıysa Google Trends'e dön
    return get_trending_topic(channel_cfg)


if __name__ == "__main__":
    from config.settings import CHANNELS
    for key, cfg in CHANNELS.items():
        topic = get_best_topic(key, cfg)
        print(f"{cfg['name']}: {topic}\n")
        time.sleep(2)
