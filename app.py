import cv2
import streamlit as st
import tempfile
from datetime import datetime
from connection.database.operations import init_db, insert_detection
from detection.model import load_yolo_model, process_frame
from schemas.validation import TespitVerisi
from connection.connection_rabbitmq import get_rabbitmq_channel, EXCHANGE_NAME
import pika
from connection.connection_redis import get_redis_client
import json
import base64
import time
from collections import deque
import threading
import os
from prometheus_client import Counter, start_http_server

# Video Kayıt Hafızası Değişkenleri
FPS = 30
GECMIS_SANIYE = 3
# Kamera son 3 saniyeyi (90 kare) sürekli aklında tutacak:
frame_buffer = deque(maxlen=FPS * GECMIS_SANIYE)

kayit_yapiliyor = False
kaydedilecek_kare_sayisi = 0
kayit_kareleri = []
hedef_nesne = ""

st.title("YOLOv26 + PostgreSQL Modüler Takip Sistemi")

init_db()
model = load_yolo_model()

@st.cache_resource
def baslat_prometheus_sayaci():
    try:
        start_http_server(8000)
    except Exception:
        pass # Port zaten açıksa umursama

    # Sayacı sadece bir kez oluşturup hafızaya alır
    return Counter('tespit_edilen_toplam_nesne', 'Yakalanan toplam nesne sayısı', ['nesne_turu'])
# Fonksiyonu çağır ve sayacı al
TESPIT_SAYACI = baslat_prometheus_sayaci()

# 2. Arayüz ve Menü Ayarları
st.sidebar.title("Görüntü Ayarları")
source = st.sidebar.radio("Görüntü Kaynağı Seçin:", ("PC Kamera", "IP Kamera", "Video Yükle"))
cooldown_seconds = st.sidebar.slider("Aynı nesneyi kaydetme sıklığı (Saniye):", 1, 10, 3)

frame_window = st.empty()
cap = None
is_running = False


def videoyu_kaydet_ve_gonder(kare_listesi, nesne_ismi, mq_channel):
    try:
        os.makedirs("kanitlar", exist_ok=True)
        dosya_adi = f"kanitlar/video_{nesne_ismi}_{int(time.time())}.mp4"

        # 1. Videoyu oluştur ve kaydet
        height, width, _ = kare_listesi[0].shape
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(dosya_adi, fourcc, 30.0, (width, height))

        for k in kare_listesi:
            out.write(k)
        out.release()

        # 2. Ollama'nın karar vermesini beklemek için süreyi uzattık (2 yerine 15)
        print(f"⏳ [KAMERA] {nesne_ismi} için Ollama'nın analizi bekleniyor (15 saniye)...")
        tehlike_onaylandi = False
        for _ in range(20):  # 20 döngü x 2 saniye = 40 saniye bekleme hakkı
            time.sleep(2)
            brain_data = redis_client.get("agent_status_brain")
            if brain_data:
                text_data = brain_data.decode('utf-8') if isinstance(brain_data, bytes) else brain_data
                if "TEHLİKELİ" in text_data.upper():
                    tehlike_onaylandi = True
                    break  # Tehlike onaylandığı an beklemeyi bırak ve aşağı geç!

        if tehlike_onaylandi:
            # TEHLİKE ONAYLANDI -> Video Ajanına gönder!
            mesaj = {
                "video_yolu": dosya_adi,
                "nesne_adi": nesne_ismi
            }
            mq_channel.basic_publish(
                exchange='',
                routing_key='video_alerts',
                body=json.dumps(mesaj),
                properties=pika.BasicProperties(delivery_mode=2)
            )
            print(f"🎬 [KAMERA] TEHLİKE ONAYLANDI! Kanıt videosu Telegram'a fırlatılıyor: {dosya_adi}")
        else:
            # GÜVENLİ VEYA ZAMAN AŞIMI -> Videoyu çöpe at
            print(f"🗑️ [KAMERA] LLM 'Güvenli' buldu veya süre doldu. Video siliniyor: {dosya_adi}")
            if os.path.exists(dosya_adi):
                os.remove(dosya_adi)

        # 3. Doğrudan global redis_client'ı kullanıyoruz
        brain_data = redis_client.get("agent_status_brain")

        if brain_data:
            # Bytes verisini String'e çevir
            text_data = brain_data.decode('utf-8') if isinstance(brain_data, bytes) else brain_data

            if "TEHLİKELİ" in text_data.upper():
                # TEHLİKE ONAYLANDI -> Video Ajanına gönder!
                mesaj = {
                    "video_yolu": dosya_adi,
                    "nesne_adi": nesne_ismi
                }
                mq_channel.basic_publish(
                    exchange='',
                    routing_key='video_alerts',
                    body=json.dumps(mesaj),
                    properties=pika.BasicProperties(delivery_mode=2)
                )
                print(f"🎬 [KAMERA] TEHLİKE ONAYLANDI! Kanıt videosu Telegram'a fırlatılıyor: {dosya_adi}")
            else:
                # GÜVENLİ -> Videoyu çöpe at, diski doldurma
                print(f"🗑️ [KAMERA] LLM 'Güvenli' buldu. Gereksiz video siliniyor: {dosya_adi}")
                if os.path.exists(dosya_adi):
                    os.remove(dosya_adi)

    except Exception as e:
        print(f"❌ Video kayıt/kontrol hatası: {e}")


if source == "PC Kamera":
    if st.sidebar.checkbox("Kamerayı Başlat"):
        cap = cv2.VideoCapture(0)
        is_running = True

elif source == "IP Kamera":
    ip_url = st.sidebar.text_input("IP Kamera URL'si:", "http://192.168.1.100:8080/video")
    if st.sidebar.checkbox("IP Kamerayı Başlat") and ip_url:
        cap = cv2.VideoCapture(ip_url)
        is_running = True

elif source == "Video Yükle":
    uploaded_file = st.sidebar.file_uploader("Video Dosyası Yükle", type=['mp4', 'avi', 'mov', 'mkv'])
    if uploaded_file is not None:
        if st.sidebar.checkbox("Videoyu Oynat"):
            tfile = tempfile.NamedTemporaryFile(delete=False)
            tfile.write(uploaded_file.read())
            cap = cv2.VideoCapture(tfile.name)
            is_running = True

if is_running and cap is not None:
    # 1. Bağlantıları al
    connection, channel = get_rabbitmq_channel()
    redis_client = get_redis_client()

    # 2. Bağlantı Kontrolleri
    if channel is None:
        st.error("RabbitMQ'ya bağlanılamadı! Lütfen Docker'ı kontrol edin.")
        is_running = False

    if redis_client is None:
        st.error("Redis'e bağlanılamadı! Lütfen Docker'ı kontrol edin.")
        is_running = False

    if is_running:
        st.success("Sistem hazır. RabbitMQ ve Redis devrede, takip başladı...")

    # --- ARAYÜZ YER TUTUCULARI ---
    st.markdown("### 📸 Son Yakalanan Hedef")
    kutu_resim = st.empty()  # Resim için ayırdığımız çerçeve

    st.markdown("---")
    st.markdown("### 🕵️‍♂️ Canlı Ajan Panosu (Microservices Dashboard)")

    col1, col2 = st.columns(2)
    kutu_vip = col1.empty()
    kutu_db = col2.empty()

    st.markdown("<br>", unsafe_allow_html=True)

    col3, col4 = st.columns(2)
    kutu_gece = col3.empty()
    kutu_istatistik = col4.empty()

    st.markdown("<br>", unsafe_allow_html=True)
    kutu_beyin = st.empty()

    st.markdown("---")

    # 3. Ana Döngü
    son_guncelleme_zamani = time.time()
    while is_running:
        success, frame = cap.read()
        if not success:
            break

        frame_buffer.append(frame.copy())
        if kayit_yapiliyor:
            kayit_kareleri.append(frame.copy())
            kaydedilecek_kare_sayisi -= 1

            # Gelecek 3 saniye de dolduysa videoyu kaydetmeye yolla!
            if kaydedilecek_kare_sayisi <= 0:
                kayit_yapiliyor = False
                # Kamerayı dondurmamak için Thread (arka plan işçisi) kullanıyoruz
                threading.Thread(
                    target=videoyu_kaydet_ve_gonder,
                    args=(kayit_kareleri, hedef_nesne, channel)
                ).start()

        annotated_frame, detected_this_frame = process_frame(model, frame)
        su_an = datetime.now()

        for nesne in detected_this_frame:
            # Eğer bu nesne Redis'te yoksa (ilk kez görülüyorsa veya süresi dolmuşsa)
            if not redis_client.exists(nesne):
                # Resmi Base64 formatına çevir
                _, buffer = cv2.imencode('.jpg', annotated_frame)
                resim_str = base64.b64encode(buffer).decode('utf-8')

                # Doğrula ve JSON'a çevir
                dogrulanmis_veri = TespitVerisi(
                    nesne_adi=nesne,
                    tespit_zamani=su_an,
                    resim_base64=resim_str
                )
                mesaj_json = dogrulanmis_veri.model_dump_json()

                # RabbitMQ Santraline (Fanout) Gönder
                channel.basic_publish(
                    exchange=EXCHANGE_NAME,
                    routing_key='',
                    body=mesaj_json,
                    properties=pika.BasicProperties(delivery_mode=2)
                )

                # İŞTE GRAFANA'YA ETİKETİ GÖNDERDİĞİMİZ TEK SATIR
                TESPIT_SAYACI.labels(nesne_turu=nesne).inc()

                redis_client.setex(nesne, cooldown_seconds, "1")

                redis_client.setex(nesne, cooldown_seconds, "1")

                # DOĞRU YER: Video kaydını sadece yeni bir nesne bulunduğunda tetikle!
                if not kayit_yapiliyor:
                    kayit_yapiliyor = True
                    kaydedilecek_kare_sayisi = FPS * 3  # Gelecek 3 saniyeyi (90 kare) daha kaydet
                    kayit_kareleri = list(frame_buffer)  # Geçmiş 3 saniyeyi hafızadan al
                    hedef_nesne = nesne  # Yakalanan nesnenin adını kaydet

        # Görüntüyü ekrana bas
        rgb_frame = cv2.cvtColor(annotated_frame, cv2.COLOR_BGR2RGB)
        frame_window.image(rgb_frame, channels="RGB")

        su_anki_zaman = time.time()

        # Arayüz güncellemeleri (Saniyede 2 kez güncellenir)
        if redis_client and (su_anki_zaman - son_guncelleme_zamani > 0.5):
            son_guncelleme_zamani = su_anki_zaman

            vip_data = redis_client.get("agent_status_vip") or "Bekleniyor..."
            vip_text = vip_data.decode('utf-8') if isinstance(vip_data, bytes) else vip_data
            kutu_vip.error(f"🎯 **VIP Ajanı**\n\n{vip_text}")

            # DB Ajanı
            db_data = redis_client.get("agent_status_db") or "Bekleniyor..."
            db_text = db_data.decode('utf-8') if isinstance(db_data, bytes) else db_data
            kutu_db.success(f"💾 **DB Ajanı**\n\n{db_text}")

            night_data = redis_client.get("agent_status_night") or "Bekleniyor..."
            night_text = night_data.decode('utf-8') if isinstance(night_data, bytes) else night_data
            kutu_gece.info(f"🦉 **Gece Bekçisi**\n\n{night_text}")

            counter_data = redis_client.get("agent_status_counter")
            if counter_data:
                try:
                    counter_text = counter_data.decode('utf-8') if isinstance(counter_data, bytes) else counter_data
                    stats = json.loads(counter_text)
                    stats_str = "\n".join([f"- {k.capitalize()}: **{v}**" for k, v in stats.items()])
                    kutu_istatistik.warning(f"📊 **İstatistik Ajanı**\n\n{stats_str}")
                except:
                    kutu_istatistik.warning("📊 **İstatistik Ajanı**\n\nVeri okunamadı.")
            else:
                kutu_istatistik.warning("📊 **İstatistik Ajanı**\n\nBekleniyor...")

            # 5. Fotoğrafçı Ajan (Resmi Ekrana Basma)
            resim_data = redis_client.get("agent_status_image_data")
            if resim_data:
                try:
                    resim_bytes = base64.b64decode(resim_data)
                    kutu_resim.image(resim_bytes, caption="🚨 Yakalanan Son Hedef")
                except Exception as e:
                    pass

            # 6. Beyin Ajanı (LLM Kararı)
            brain_data = redis_client.get("agent_status_brain")
            if brain_data:
                text_data = brain_data.decode('utf-8') if isinstance(brain_data, bytes) else brain_data
                if "TEHLİKELİ" in text_data.upper():
                    kutu_beyin.error(f"🧠 **Beyin Ajanı (LLM Analizi)**\n\n{text_data}")
                else:
                    kutu_beyin.info(f"🧠 **Beyin Ajanı (LLM Analizi)**\n\n{text_data}")
            else:
                kutu_beyin.info("🧠 **Beyin Ajanı (LLM Analizi)**\n\nAnaliz bekleniyor...")

    cap.release()
    if connection and connection.is_open:
        connection.close()

else:
    st.info("Lütfen sol menüden bir kaynak seçip başlatın.")