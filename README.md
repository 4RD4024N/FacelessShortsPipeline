# Shorts Pipeline — Kurulum & Kullanım

## 1. Gereksinimler
- Python 3.11+
- FFmpeg (sistem paketleri)
- VPS önerisi: Ubuntu 22.04, 2 CPU, 4GB RAM (~$6/ay DigitalOcean)

## 2. Kurulum

```bash
# FFmpeg kur (Ubuntu)
sudo apt install ffmpeg -y

# Python bağımlılıkları kur
pip install -r requirements.txt

# Proje yapısı
mkdir -p output/{audio,video/{raw,final},thumbnail} logs tokens
```

## 3. API Anahtarları

### Anthropic (Claude API)
1. https://console.anthropic.com → API Keys → Create Key
2. `config/settings.py` içine `ANTHROPIC_API_KEY` olarak gir

### Pexels (Stok Video)
1. https://www.pexels.com/api/ → Get Started → Ücretsiz
2. `config/settings.py` içine `PEXELS_API_KEY` olarak gir

### YouTube Data API v3
1. https://console.cloud.google.com → Yeni Proje
2. APIs → YouTube Data API v3 → Enable
3. Credentials → OAuth 2.0 Client ID → Desktop App
4. `client_secrets.json` olarak kaydet (proje kökü)
5. Her kanal için ayrı OAuth token gerekir:
   ```bash
   python setup_youtube_auth.py --channel personal_finance
   ```

## 4. Kanal Ayarları

`config/settings.py` içinde `CHANNELS` sözlüğünde her kanal için:
- `youtube_channel_id`: YouTube Studio → Özelleştirme → Temel Bilgiler → Kanal ID
- `oauth_token_file`: Her kanal için ayrı token dosyası

## 5. Çalıştırma

```bash
# Tüm kanalları hemen çalıştır (test)
python main.py --mode run_now

# Tek kanal test
python main.py --mode single --channel personal_finance

# Zamanlayıcı başlat (VPS'te sürekli çalışır)
nohup python main.py --mode schedule > logs/scheduler.log 2>&1 &

# Log takip
tail -f logs/pipeline.log
```

## 6. Maliyet Tablosu (Aylık)

| Hizmet           | Maliyet      | Not                        |
|------------------|-------------|----------------------------|
| Edge TTS         | Ücretsiz    | Microsoft, sınırsız        |
| Claude API       | ~$15/ay     | 150 video × $0.10          |
| Pexels API       | Ücretsiz    | 200 video/saat limit       |
| FFmpeg           | Ücretsiz    | Açık kaynak                |
| VPS (Ubuntu)     | $6-12/ay    | DigitalOcean/Hetzner        |
| **TOPLAM**       | **~$21-27** | **5 kanal × 30 gün**       |

## 7. Pipeline Akışı

```
06:00 → Trend araştır (pytrends + RSS)
06:02 → Script üret (Claude API)
06:04 → Ses üret (Edge TTS, ücretsiz)
06:06 → Pexels video indir
06:08 → SRT altyazı oluştur
06:10 → FFmpeg ile render (1080x1920, 30fps)
06:15 → Thumbnail oluştur (Pillow)
06:16 → YouTube upload (Data API v3)
→ Sonraki kanal için 30 dk bekle
```

## 8. YouTube Upload Modülü

```bash
# Upload modülü ayrı (OAuth gerektiriyor)
python modules/youtube_uploader.py --video output/video/final/XXX.mp4 \
  --thumbnail output/thumbnail/XXX.jpg \
  --channel personal_finance
```

## 9. Sorun Giderme

**Edge TTS çalışmıyor:**
```bash
pip install edge-tts --upgrade
python -c "import asyncio; import edge_tts; asyncio.run(edge_tts.list_voices())"
```

**FFmpeg bulunamadı:**
```bash
sudo apt install ffmpeg -y
ffmpeg -version
```

**Pexels video indirmiyor:**
- API anahtarını kontrol et
- Kota limitini kontrol et (200 req/saat ücretsiz)
