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

st.title("YOLOv26 + PostgreSQL Modüler Takip Sistemi")

init_db()
model = load_yolo_model()

# 2. Arayüz ve Menü Ayarları
st.sidebar.title("Görüntü Ayarları")
source = st.sidebar.radio("Görüntü Kaynağı Seçin:", ("PC Kamera", "IP Kamera", "Video Yükle"))
cooldown_seconds = st.sidebar.slider("Aynı nesneyi kaydetme sıklığı (Saniye):", 1, 10, 3)

frame_window = st.empty()
cap = None
is_running = False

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

                redis_client.setex(nesne, cooldown_seconds, "1")

        # Görüntüyü ekrana bas (Tekrar eden satır temizlendi)
        rgb_frame = cv2.cvtColor(annotated_frame, cv2.COLOR_BGR2RGB)
        frame_window.image(rgb_frame, channels="RGB")
        su_anki_zaman = time.time()
        if redis_client:
            if redis_client and (su_anki_zaman - son_guncelleme_zamani > 0.5):
                son_guncelleme_zamani = su_anki_zaman

            vip_data = redis_client.get("agent_status_vip") or "Bekleniyor..."
            kutu_vip.error(f"🎯 **VIP Ajanı**\n\n{vip_data}")

            # DB Ajanı
            db_data = redis_client.get("agent_status_db") or "Bekleniyor..."
            kutu_db.success(f"💾 **DB Ajanı**\n\n{db_data}")

            night_data = redis_client.get("agent_status_night") or "Bekleniyor..."
            kutu_gece.info(f"🦉 **Gece Bekçisi**\n\n{night_data}")

            counter_data = redis_client.get("agent_status_counter")
            if counter_data:
                try:
                    stats = json.loads(counter_data)
                    stats_str = "\n".join([f"- {k.capitalize()}: **{v}**" for k, v in stats.items()])
                    kutu_istatistik.warning(f"📊 **İstatistik Ajanı**\n\n{stats_str}")
                except:
                    kutu_istatistik.warning("📊 **İstatistik Ajanı**\n\nVeri okunamadı.")
            else:
                kutu_istatistik.warning("📊 **İstatistik Ajanı**\n\nBekleniyor...")

            # 5. Fotoğrafçı Ajan (Resmi Ekrana Basma - EKSİK OLAN KISIM EKLENDİ)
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
                    # Veri bytes ise stringe çevir, zaten string ise dokunma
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