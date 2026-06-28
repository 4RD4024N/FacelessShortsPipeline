"""
Shorts Pipeline - Streamlit Arayüzü
"""

import streamlit as st
import sys
import json
import os
import threading
import queue
import time
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).parent
sys.path.insert(0, str(BASE_DIR))

st.set_page_config(
    page_title="Shorts Pipeline",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── KANAL AYARLARINI JSON'DA SAKLA ───────────────────────
CHANNELS_FILE = BASE_DIR / "config" / "channels.json"

def load_channels() -> dict:
    if CHANNELS_FILE.exists():
        with open(CHANNELS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    # İlk çalıştırmada settings.py'den al
    try:
        from config.settings import CHANNELS
        save_channels(CHANNELS)
        return CHANNELS
    except Exception:
        return {}

def save_channels(channels: dict):
    CHANNELS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(CHANNELS_FILE, "w", encoding="utf-8") as f:
        json.dump(channels, f, ensure_ascii=False, indent=2)

# ── AYARLAR JSON ──────────────────────────────────────────
SETTINGS_FILE = BASE_DIR / "config" / "ui_settings.json"

def load_settings() -> dict:
    defaults = {
        "anthropic_api_key": "",
        "pexels_api_key": "",
        "telegram_bot_token": "",
        "telegram_chat_id": "",
        "daily_run_hour": 6,
        "upload_gap_minutes": 30,
    }
    if SETTINGS_FILE.exists():
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            saved = json.load(f)
            defaults.update(saved)
    else:
        try:
            from config.settings import (
                ANTHROPIC_API_KEY, PEXELS_API_KEY,
                TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, SCHEDULE
            )
            defaults["anthropic_api_key"]    = ANTHROPIC_API_KEY
            defaults["pexels_api_key"]       = PEXELS_API_KEY
            defaults["telegram_bot_token"]   = TELEGRAM_BOT_TOKEN
            defaults["telegram_chat_id"]     = TELEGRAM_CHAT_ID
            defaults["daily_run_hour"]       = SCHEDULE["daily_run_hour"]
            defaults["upload_gap_minutes"]   = SCHEDULE["upload_gap_minutes"]
        except Exception:
            pass
    return defaults

def save_settings(settings: dict):
    SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(settings, f, ensure_ascii=False, indent=2)

# ── SIDEBAR ───────────────────────────────────────────────
with st.sidebar:
    st.title("🎬 Shorts Pipeline")
    st.markdown("---")
    page = st.radio(
        "Sayfa",
        ["📊 Dashboard", "📺 Kanallar", "▶️ Pipeline Çalıştır", "🎥 Video Çıktıları", "⚙️ Ayarlar"],
        label_visibility="collapsed",
    )
    st.markdown("---")
    st.caption("Shorts Pipeline v1.0")

# ═══════════════════════════════════════════════════════════
# SAYFA 1: DASHBOARD
# ═══════════════════════════════════════════════════════════
if page == "📊 Dashboard":
    st.title("📊 Dashboard")

    channels = load_channels()
    settings = load_settings()

    # Üst metrikler
    col1, col2, col3, col4 = st.columns(4)

    video_dir = BASE_DIR / "output" / "video" / "final"
    video_count = len(list(video_dir.glob("*.mp4"))) if video_dir.exists() else 0

    audio_dir = BASE_DIR / "output" / "audio"
    audio_count = len(list(audio_dir.glob("*.mp3"))) if audio_dir.exists() else 0

    log_file = BASE_DIR / "logs" / "pipeline.log"
    last_run = "—"
    if log_file.exists():
        lines = log_file.read_text(encoding="utf-8", errors="replace").splitlines()
        for line in reversed(lines):
            if "[START]" in line or "Kanal:" in line:
                last_run = line[:19]
                break

    col1.metric("Toplam Kanal", len(channels))
    col2.metric("Üretilen Video", video_count)
    col3.metric("Ses Dosyası", audio_count)
    col4.metric("Son Çalışma", last_run)

    st.markdown("---")

    # API durumu
    st.subheader("API Durumu")
    c1, c2 = st.columns(2)
    with c1:
        ak = settings.get("anthropic_api_key", "")
        if ak and not ak.startswith("sk-ant-YOUR"):
            st.success("✅ Anthropic API — Tanımlı")
        else:
            st.error("❌ Anthropic API — Eksik")
    with c2:
        pk = settings.get("pexels_api_key", "")
        if pk and pk != "YOUR_PEXELS_KEY":
            st.success("✅ Pexels API — Tanımlı")
        else:
            st.error("❌ Pexels API — Eksik")

    st.markdown("---")

    # YouTube credential durumu
    st.subheader("YouTube Bağlantı Durumu")
    from dotenv import dotenv_values
    env_vals   = dotenv_values(BASE_DIR / ".env")
    client_ok  = bool(env_vals.get("YOUTUBE_CLIENT_ID", "").strip())
    token_ok   = bool(env_vals.get("YOUTUBE_REFRESH_TOKEN", "").strip())

    c_yt1, c_yt2 = st.columns(2)
    with c_yt1:
        if client_ok and token_ok:
            st.success("✅ YouTube OAuth — Bağlı")
        elif client_ok:
            st.warning("⚠️ YouTube — Token eksik (`python youtube_auth.py`)")
        else:
            st.error("❌ YouTube — Client ID girilmemiş")

    with c_yt2:
        yt_cols = st.columns(len(channels) if channels else 1)
        for i, (key, cfg) in enumerate(channels.items()):
            ch_id = env_vals.get(f"YOUTUBE_CHANNEL_ID_{key.upper()}", "")
            ch_ok = bool(ch_id) and not ch_id.startswith("UC_FILL")
            with yt_cols[i]:
                st.markdown(f"**{cfg['name']}**")
                st.success("✅ ID var") if ch_ok else st.warning("⚠️ ID eksik")

    st.markdown("---")

    # Kanal özeti
    st.subheader("Kanallar")
    if channels:
        for key, cfg in channels.items():
            ch_id = env_vals.get(f"YOUTUBE_CHANNEL_ID_{key.upper()}", "")
            ch_ok = bool(ch_id) and not ch_id.startswith("UC_FILL")
            c1, c2, c3 = st.columns([3, 2, 1])
            c1.markdown(f"**{cfg['name']}** — {cfg['niche']}")
            c2.markdown(f"`{cfg.get('tts_voice','—')}` · {cfg.get('target_duration','—')}s")
            c3.markdown("✅" if ch_ok else "⚠️ ID eksik")
    else:
        st.info("Henüz kanal tanımlanmamış. 'Kanallar' sayfasından ekle.")

    # Son loglar
    st.markdown("---")
    st.subheader("Son Loglar")
    if log_file.exists():
        lines = log_file.read_text(encoding="utf-8", errors="replace").splitlines()
        last_lines = lines[-30:] if len(lines) > 30 else lines
        st.code("\n".join(last_lines), language=None)
    else:
        st.info("Henüz log dosyası yok.")

# ═══════════════════════════════════════════════════════════
# SAYFA 2: KANAL YÖNETİMİ
# ═══════════════════════════════════════════════════════════
elif page == "📺 Kanallar":
    st.title("📺 Kanal Yönetimi")
    channels = load_channels()

    tab_list, tab_add, tab_edit = st.tabs(["Kanal Listesi", "Yeni Kanal Ekle", "Kanal Düzenle / Sil"])

    # ── LİSTE ──
    with tab_list:
        if not channels:
            st.info("Henüz kanal yok.")
        else:
            for key, cfg in channels.items():
                with st.container(border=True):
                    c1, c2 = st.columns([4, 1])
                    with c1:
                        st.markdown(f"### {cfg['name']}")
                        st.markdown(f"**Niş:** {cfg['niche']}")
                        st.markdown(f"**Ses:** `{cfg.get('tts_voice','—')}` | **Hız:** `{cfg.get('tts_speed','—')}` | **Hedef süre:** `{cfg.get('target_duration','—')}s`")
                        st.markdown(f"**Hook stili:** {cfg.get('hook_style','—')}")
                        st.markdown(f"**Keywords:** {', '.join(cfg.get('keywords', []))}")
                    with c2:
                        st.markdown(f"`{key}`")

    # ── YENİ KANAL ──
    with tab_add:
        st.subheader("Yeni Kanal Ekle")

        from modules.audio_generator import RECOMMENDED_VOICES

        with st.form("add_channel_form"):
            col1, col2 = st.columns(2)
            with col1:
                new_key  = st.text_input("Kanal Key (benzersiz, boşluksuz)", placeholder="ornek_kanal")
                new_name = st.text_input("Kanal Adı", placeholder="ExampleShorts")
                new_niche = st.text_input("Niş (İngilizce)", placeholder="personal finance and investing")
                new_hook = st.selectbox("Hook Stili", [
                    "shocking statistic", "common mistake", "before after",
                    "surprising science", "story hook", "question hook"
                ])
            with col2:
                new_voice = st.selectbox("TTS Sesi", list(RECOMMENDED_VOICES.keys()),
                                         format_func=lambda x: f"{x} — {RECOMMENDED_VOICES[x]}")
                new_speed = st.select_slider("TTS Hız", options=["-10%","+0%","+10%","+15%","+20%","+25%","+30%"], value="+15%")
                new_duration = st.slider("Hedef Süre (saniye)", 30, 59, 55)
                new_style = st.text_input("Stil Prompt", placeholder="financial advisor explaining clearly")

            new_keywords_raw = st.text_area("Keywords (virgülle ayır)", placeholder="budgeting tips, saving money, passive income")
            new_yt_id = st.text_input("YouTube Kanal ID (opsiyonel)", placeholder="UC...")

            submitted = st.form_submit_button("✅ Kanal Ekle", use_container_width=True)
            if submitted:
                if not new_key or not new_name or not new_niche:
                    st.error("Key, ad ve niş alanları zorunlu.")
                elif new_key in channels:
                    st.error(f"'{new_key}' key'i zaten mevcut.")
                elif " " in new_key:
                    st.error("Kanal key boşluk içeremez.")
                else:
                    keywords = [k.strip() for k in new_keywords_raw.split(",") if k.strip()]
                    channels[new_key] = {
                        "name": new_name,
                        "niche": new_niche,
                        "keywords": keywords if keywords else [new_niche],
                        "tts_voice": new_voice,
                        "tts_speed": new_speed,
                        "style_prompt": new_style or f"{new_niche} expert explaining clearly",
                        "hook_style": new_hook,
                        "target_duration": new_duration,
                        "youtube_channel_id": new_yt_id or "UC_FILL_ME",
                        "oauth_token_file": f"tokens/{new_key}_token.json",
                    }
                    save_channels(channels)
                    st.success(f"'{new_name}' kanalı eklendi!")
                    st.rerun()

    # ── DÜZENLE / SİL ──
    with tab_edit:
        if not channels:
            st.info("Düzenlenecek kanal yok.")
        else:
            selected_key = st.selectbox("Kanal seç", list(channels.keys()),
                                        format_func=lambda k: f"{channels[k]['name']} ({k})")
            cfg = channels[selected_key]

            from modules.audio_generator import RECOMMENDED_VOICES

            with st.form("edit_channel_form"):
                col1, col2 = st.columns(2)
                with col1:
                    e_name    = st.text_input("Kanal Adı", value=cfg["name"])
                    e_niche   = st.text_input("Niş", value=cfg["niche"])
                    e_hook    = st.selectbox("Hook Stili", [
                        "shocking statistic","common mistake","before after",
                        "surprising science","story hook","question hook"
                    ], index=["shocking statistic","common mistake","before after",
                               "surprising science","story hook","question hook"].index(
                                   cfg.get("hook_style","shocking statistic")) if cfg.get("hook_style") in [
                                       "shocking statistic","common mistake","before after",
                                       "surprising science","story hook","question hook"] else 0)
                with col2:
                    voice_list = list(RECOMMENDED_VOICES.keys())
                    cur_voice  = cfg.get("tts_voice", voice_list[0])
                    e_voice    = st.selectbox("TTS Sesi", voice_list,
                                              index=voice_list.index(cur_voice) if cur_voice in voice_list else 0,
                                              format_func=lambda x: f"{x} — {RECOMMENDED_VOICES[x]}")
                    speed_opts = ["-10%","+0%","+10%","+15%","+20%","+25%","+30%"]
                    cur_speed  = cfg.get("tts_speed", "+15%")
                    e_speed    = st.select_slider("TTS Hız", options=speed_opts,
                                                  value=cur_speed if cur_speed in speed_opts else "+15%")
                    e_duration = st.slider("Hedef Süre (s)", 30, 59, cfg.get("target_duration", 55))
                    e_style    = st.text_input("Stil Prompt", value=cfg.get("style_prompt",""))

                e_keywords = st.text_area("Keywords (virgülle ayır)",
                                          value=", ".join(cfg.get("keywords",[])))
                e_yt_id    = st.text_input("YouTube Kanal ID", value=cfg.get("youtube_channel_id",""))

                col_save, col_del = st.columns(2)
                save_btn   = col_save.form_submit_button("💾 Kaydet", use_container_width=True)
                delete_btn = col_del.form_submit_button("🗑️ Kanalı Sil", use_container_width=True, type="secondary")

                if save_btn:
                    keywords = [k.strip() for k in e_keywords.split(",") if k.strip()]
                    channels[selected_key].update({
                        "name": e_name,
                        "niche": e_niche,
                        "keywords": keywords,
                        "tts_voice": e_voice,
                        "tts_speed": e_speed,
                        "style_prompt": e_style,
                        "hook_style": e_hook,
                        "target_duration": e_duration,
                        "youtube_channel_id": e_yt_id,
                    })
                    save_channels(channels)
                    st.success("Kanal güncellendi!")
                    st.rerun()

                if delete_btn:
                    del channels[selected_key]
                    save_channels(channels)
                    st.success(f"'{selected_key}' silindi.")
                    st.rerun()

# ═══════════════════════════════════════════════════════════
# SAYFA 3: PİPELINE ÇALIŞTIR
# ═══════════════════════════════════════════════════════════
elif page == "▶️ Pipeline Çalıştır":
    st.title("▶️ Pipeline Çalıştır")

    channels = load_channels()
    settings = load_settings()

    if not channels:
        st.warning("Önce 'Kanallar' sayfasından kanal ekle.")
        st.stop()

    # API kontrol
    ak = settings.get("anthropic_api_key","")
    pk = settings.get("pexels_api_key","")
    if not ak or ak.startswith("sk-ant-YOUR") or not pk or pk == "YOUR_PEXELS_KEY":
        st.error("⚠️ API anahtarları eksik. Önce 'Ayarlar' sayfasını doldur.")
        st.stop()

    tab_single, tab_all = st.tabs(["Tek Kanal", "Tüm Kanallar"])

    def patch_settings_env(settings: dict):
        """Pipeline çalışmadan önce API key'leri ortam değişkenine yaz."""
        os.environ["ANTHROPIC_API_KEY"] = settings.get("anthropic_api_key","")
        os.environ["PEXELS_API_KEY"]    = settings.get("pexels_api_key","")

    def run_pipeline_in_thread(channel_key: str, channel_cfg: dict, log_queue: queue.Queue):
        """Pipeline'ı ayrı thread'de çalıştır, logları queue'ya gönder."""
        import logging

        class QueueHandler(logging.Handler):
            def emit(self, record):
                log_queue.put(self.format(record))

        # Geçici logger
        logger = logging.getLogger(f"ui_{channel_key}")
        logger.setLevel(logging.INFO)
        qh = QueueHandler()
        qh.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
        logger.addHandler(qh)
        logger.propagate = False

        patch_settings_env(settings)

        # settings.py'yi runtime'da override et
        import config.settings as cs
        cs.ANTHROPIC_API_KEY = settings["anthropic_api_key"]
        cs.PEXELS_API_KEY    = settings["pexels_api_key"]

        try:
            import importlib, modules.script_generator as sg, modules.video_producer as vp
            import anthropic as _ant
            sg.client = _ant.Anthropic(api_key=settings["anthropic_api_key"])
            importlib.reload(vp)  # PEXELS_API_KEY yeniden okunur

            from main import run_channel_pipeline

            # root logger'a da queue ekle
            root = logging.getLogger()
            root.addHandler(qh)

            result = run_channel_pipeline(channel_key, channel_cfg)
            if result:
                log_queue.put(f"__DONE__{json.dumps({'video': result['video_path'], 'topic': result['topic']})}")
            else:
                log_queue.put("__FAIL__")
        except Exception as e:
            log_queue.put(f"[HATA] {e}")
            log_queue.put("__FAIL__")

    # ── TEK KANAL ──
    with tab_single:
        st.subheader("Tek Kanal Pipeline")

        selected = st.selectbox(
            "Kanal seç",
            list(channels.keys()),
            format_func=lambda k: f"{channels[k]['name']} — {channels[k]['niche']}"
        )
        cfg = channels[selected]

        with st.expander("Kanal Detayları"):
            c1, c2, c3 = st.columns(3)
            c1.markdown(f"**Ses:** {cfg.get('tts_voice')}")
            c2.markdown(f"**Hız:** {cfg.get('tts_speed')}")
            c3.markdown(f"**Süre:** {cfg.get('target_duration')}s")
            st.markdown(f"**Hook:** {cfg.get('hook_style')} | **Stil:** {cfg.get('style_prompt')}")

        # Opsiyonel: Manuel konu
        custom_topic = st.text_input(
            "Konu (boş bırakırsan otomatik trend araştırılır)",
            placeholder="Örn: credit card interest rates"
        )

        run_btn = st.button("▶️ Pipeline Başlat", type="primary", use_container_width=True)

        if run_btn:
            if custom_topic:
                # Kanalın keyword listesini geçici override et
                cfg = dict(cfg)
                cfg["_custom_topic"] = custom_topic

            log_box    = st.empty()
            status_box = st.empty()
            logs       = []
            q          = queue.Queue()

            # Thread başlat
            t = threading.Thread(
                target=run_pipeline_in_thread,
                args=(selected, cfg, q),
                daemon=True
            )
            t.start()
            status_box.info("⏳ Pipeline çalışıyor...")

            while t.is_alive() or not q.empty():
                try:
                    msg = q.get(timeout=0.3)
                    if msg.startswith("__DONE__"):
                        data = json.loads(msg[8:])
                        status_box.success(f"✅ Tamamlandı! Konu: {data['topic']}")
                        st.balloons()
                        video_path = data.get("video")
                        if video_path and Path(video_path).exists():
                            st.video(video_path)
                    elif msg == "__FAIL__":
                        status_box.error("❌ Pipeline başarısız. Logları kontrol et.")
                    else:
                        logs.append(msg)
                        log_box.code("\n".join(logs[-40:]), language=None)
                except queue.Empty:
                    time.sleep(0.1)

    # ── TÜM KANALLAR ──
    with tab_all:
        st.subheader("Tüm Kanalları Çalıştır")
        st.warning(f"⚠️ Bu işlem {len(channels)} kanal × pipeline süresini alır. Kanallar arası {settings.get('upload_gap_minutes',30)} dk bekleme vardır.")

        if st.button("▶️ Tümünü Başlat", type="primary", use_container_width=True):
            progress  = st.progress(0)
            log_all   = st.empty()
            all_logs  = []
            total     = len(channels)

            for i, (key, cfg) in enumerate(channels.items()):
                st.markdown(f"**{i+1}/{total} — {cfg['name']}**")
                q = queue.Queue()
                t = threading.Thread(target=run_pipeline_in_thread, args=(key, cfg, q), daemon=True)
                t.start()

                while t.is_alive() or not q.empty():
                    try:
                        msg = q.get(timeout=0.3)
                        if not msg.startswith("__"):
                            all_logs.append(msg)
                            log_all.code("\n".join(all_logs[-50:]), language=None)
                    except queue.Empty:
                        time.sleep(0.1)

                progress.progress((i + 1) / total)

                if i < total - 1:
                    gap = settings.get("upload_gap_minutes", 30) * 60
                    with st.spinner(f"Sonraki kanal için {settings.get('upload_gap_minutes',30)} dk bekleniyor..."):
                        time.sleep(gap)

            st.success("✅ Tüm kanallar tamamlandı!")

# ═══════════════════════════════════════════════════════════
# SAYFA 4: VİDEO ÇIKTILARI
# ═══════════════════════════════════════════════════════════
elif page == "🎥 Video Çıktıları":
    st.title("🎥 Video Çıktıları")

    video_dir = BASE_DIR / "output" / "video" / "final"
    thumb_dir = BASE_DIR / "output" / "thumbnail"

    if not video_dir.exists() or not list(video_dir.glob("*.mp4")):
        st.info("Henüz üretilmiş video yok. Pipeline çalıştır.")
        st.stop()

    videos = sorted(video_dir.glob("*.mp4"), key=os.path.getmtime, reverse=True)

    # Filtre
    channels   = load_channels()
    ch_names   = ["Tümü"] + [cfg["name"] for cfg in channels.values()]
    ch_keys    = [None]   + list(channels.keys())
    filter_idx = st.selectbox("Kanala göre filtrele", range(len(ch_names)),
                               format_func=lambda i: ch_names[i])
    filter_key = ch_keys[filter_idx]

    if filter_key:
        videos = [v for v in videos if v.name.startswith(filter_key)]

    st.markdown(f"**{len(videos)} video**")
    st.markdown("---")

    cols_per_row = 3
    for i in range(0, len(videos), cols_per_row):
        cols = st.columns(cols_per_row)
        for j, col in enumerate(cols):
            idx = i + j
            if idx >= len(videos):
                break
            vpath = videos[idx]
            with col:
                # Thumbnail var mı?
                thumb_name = vpath.stem.replace("_final","_thumb") + ".jpg"
                thumb_path = thumb_dir / thumb_name
                if thumb_path.exists():
                    st.image(str(thumb_path), use_container_width=True)

                st.video(str(vpath))
                size_mb = vpath.stat().st_size / (1024*1024)
                mtime   = datetime.fromtimestamp(vpath.stat().st_mtime).strftime("%d.%m.%Y %H:%M")
                st.caption(f"📁 {vpath.name}")
                st.caption(f"📅 {mtime} | 💾 {size_mb:.1f} MB")

                # İndir butonu
                with open(vpath, "rb") as f:
                    st.download_button(
                        label="⬇️ İndir",
                        data=f,
                        file_name=vpath.name,
                        mime="video/mp4",
                        use_container_width=True,
                        key=f"dl_{vpath.name}"
                    )

# ═══════════════════════════════════════════════════════════
# SAYFA 5: AYARLAR
# ═══════════════════════════════════════════════════════════
elif page == "⚙️ Ayarlar":
    st.title("⚙️ Ayarlar")

    settings = load_settings()

    with st.form("settings_form"):
        st.subheader("API Anahtarları")
        col1, col2 = st.columns(2)
        with col1:
            new_anthropic = st.text_input(
                "Anthropic API Key",
                value=settings.get("anthropic_api_key",""),
                type="password",
                help="console.anthropic.com adresinden al"
            )
        with col2:
            new_pexels = st.text_input(
                "Pexels API Key",
                value=settings.get("pexels_api_key",""),
                type="password",
                help="pexels.com/api adresinden al"
            )

        st.markdown("---")
        st.subheader("Telegram Bildirim (Opsiyonel)")
        col3, col4 = st.columns(2)
        with col3:
            new_tg_token = st.text_input("Bot Token", value=settings.get("telegram_bot_token",""), type="password")
        with col4:
            new_tg_chat  = st.text_input("Chat ID", value=settings.get("telegram_chat_id",""))

        st.markdown("---")
        st.subheader("Zamanlama")
        col5, col6 = st.columns(2)
        with col5:
            new_hour = st.slider("Günlük Çalışma Saati", 0, 23, settings.get("daily_run_hour", 6),
                                 help="Otomatik pipeline her gün bu saatte başlar")
        with col6:
            new_gap  = st.slider("Kanallar Arası Bekleme (dakika)", 0, 120, settings.get("upload_gap_minutes", 30))

        st.markdown("---")
        st.subheader("FFmpeg Yolu (Opsiyonel)")
        ffmpeg_path = st.text_input(
            "FFmpeg exe yolu (boş = PATH'den arar)",
            value=settings.get("ffmpeg_path",""),
            placeholder=r"C:\ffmpeg\bin\ffmpeg.exe"
        )

        saved = st.form_submit_button("💾 Ayarları Kaydet", type="primary", use_container_width=True)
        if saved:
            settings.update({
                "anthropic_api_key":  new_anthropic,
                "pexels_api_key":     new_pexels,
                "telegram_bot_token": new_tg_token,
                "telegram_chat_id":   new_tg_chat,
                "daily_run_hour":     new_hour,
                "upload_gap_minutes": new_gap,
                "ffmpeg_path":        ffmpeg_path,
            })
            save_settings(settings)
            st.success("✅ Ayarlar kaydedildi!")

    st.markdown("---")
    st.subheader("Sistem Kontrolü")
    if st.button("🔍 Bağımlılıkları Kontrol Et"):
        checks = {
            "FFmpeg": False,
            "edge-tts": False,
            "anthropic": False,
            "moviepy": False,
            "Pillow": False,
            "requests": False,
        }
        import subprocess as sp
        try:
            ffp = settings.get("ffmpeg_path","") or "ffmpeg"
            sp.run([ffp, "-version"], capture_output=True, timeout=5)
            checks["FFmpeg"] = True
        except Exception:
            pass
        for pkg in ["edge_tts","anthropic","moviepy","PIL","requests"]:
            label = {"edge_tts":"edge-tts","PIL":"Pillow"}.get(pkg, pkg)
            try:
                __import__(pkg)
                checks[label] = True
            except ImportError:
                pass

        cols = st.columns(3)
        for i, (name, ok) in enumerate(checks.items()):
            cols[i % 3].markdown(f"{'✅' if ok else '❌'} **{name}**")
