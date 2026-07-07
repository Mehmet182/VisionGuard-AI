import cv2
import streamlit as st
import tempfile
from datetime import datetime
from connection.database.operations import init_db, insert_detection
from detection.model import load_yolo_model, process_frame
from schemas.validation import TespitVerisi
from connection.connection_rabbitmq import get_rabbitmq_channel, QUEUE_NAME , EXCHANGE_NAME
import pika
from connection.connection_redis import get_redis_client
import json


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

# 3. Kaynak Seçimi (Aynı kaldı)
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

# 4. Ana Görüntü ve Veritabanı Döngüsü
if is_running and cap is not None:
    # 1. Bağlantıları al
    connection, channel = get_rabbitmq_channel()
    redis_client = get_redis_client()

    # 2. Bağlantı Kontrolleri (Hatalar düzeltildi ve mesajlar birleştirildi)
    if channel is None:
        st.error("RabbitMQ'ya bağlanılamadı! Lütfen Docker'ı kontrol edin.")
        is_running = False

    if redis_client is None:
        st.error("Redis'e bağlanılamadı! Lütfen Docker'ı kontrol edin.")
        is_running = False

        # İki bağlantıdan biri bile koptuysa döngüye girmemesi için son kontrol
    if is_running:
        st.success("Sistem hazır. RabbitMQ ve Redis devrede, takip başladı...")

    st.markdown("---")
    st.markdown("### 🕵️‍♂️ Canlı Ajan Panosu (Microservices Dashboard)")

    col1, col2 = st.columns(2)
    kutu_vip = col1.empty()
    kutu_db = col2.empty()

    st.markdown("<br>", unsafe_allow_html=True)  # Satırlar arasına ufak bir boşluk

    col3, col4 = st.columns(2)
    kutu_gece = col3.empty()
    kutu_istatistik = col4.empty()

    st.markdown("---")

    # 3. Ana Döngü
    while is_running:
        success, frame = cap.read()
        if not success:
            break

        annotated_frame, detected_this_frame = process_frame(model, frame)
        su_an = datetime.now()

        for nesne in detected_this_frame:
            # SADECE REDİS MANTIĞI: last_saved tamamen çöpe atıldı!
            # Eğer bu nesne Redis'te yoksa (yani süresi dolmuşsa veya ilk kez görülüyorsa)
            if not redis_client.exists(nesne):
                # Doğrula ve JSON'a çevir
                dogrulanmis_veri = TespitVerisi(
                    nesne_adi=nesne,
                    tespit_zamani=su_an
                )
                mesaj_json = dogrulanmis_veri.model_dump_json()


                # RabbitMQ'ya gönder
                #channel.basic_publish(
                #    exchange='',
                #    routing_key=QUEUE_NAME,
                #    body=mesaj_json,
                #    properties=pika.BasicProperties(delivery_mode=2)
                #)
                
                channel.basic_publish(
                    exchange=EXCHANGE_NAME,  # Santralin adı
                    routing_key='',  # Fanout (yayın) yapacağımız için boş bırakılır
                    body=mesaj_json,
                    properties=pika.BasicProperties(delivery_mode=2)
                )

                # Redis'e süreli (cooldown_seconds kadar) kayıt at
                redis_client.setex(nesne, cooldown_seconds, "1")

        # Görüntüyü ekrana bas
        rgb_frame = cv2.cvtColor(annotated_frame, cv2.COLOR_BGR2RGB)
        frame_window.image(rgb_frame, channels="RGB")

        # Görüntüyü ekrana bas
        rgb_frame = cv2.cvtColor(annotated_frame, cv2.COLOR_BGR2RGB)
        frame_window.image(rgb_frame, channels="RGB")

        # --- CANLI PANO GÜNCELLEMESİ ---
        if redis_client:
            # 1. VIP Ajanı
            vip_data = redis_client.get("agent_status_vip") or "Bekleniyor..."
            kutu_vip.error(f"🎯 **VIP Ajanı**\n\n{vip_data}")

            # 2. DB Ajanı
            db_data = redis_client.get("agent_status_db") or "Bekleniyor..."
            kutu_db.success(f"💾 **DB Ajanı**\n\n{db_data}")

            # 3. Gece Bekçisi Ajanı
            night_data = redis_client.get("agent_status_night") or "Bekleniyor..."
            kutu_gece.info(f"🦉 **Gece Bekçisi**\n\n{night_data}")

            # 4. İstatistik Ajanı (JSON'dan okuma)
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

    cap.release()
    if connection and connection.is_open:
        connection.close()

else:
    st.info("Lütfen sol menüden bir kaynak seçip başlatın.")