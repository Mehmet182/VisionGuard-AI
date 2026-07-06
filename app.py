import cv2
import streamlit as st
import tempfile
from datetime import datetime
from database.operations import init_db, insert_detection
from detection.model import load_yolo_model, process_frame
from schemas.validation import TespitVerisi
import pika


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
    last_saved = {}
    st.success("Sistem modüler yapıda çalışıyor. Takip başladı...")

    while is_running:
        success, frame = cap.read()
        if not success:
            break

        # Görüntüyü işlemesi için yazdığımız fonksiyona gönderiyoruz
        annotated_frame, detected_this_frame = process_frame(model, frame)

        su_an = datetime.now()

        # Tespit edilen nesneleri veritabanı modülüne gönderiyoruz
        for nesne in detected_this_frame:
            son_kayit = last_saved.get(nesne)

            if son_kayit is None or (su_an - son_kayit).total_seconds() >= cooldown_seconds:
                # 1. Pydantic modelini oluştur ve veriyi doğrula
                dogrulanmis_veri = TespitVerisi(
                    nesne_adi=nesne,
                    tespit_zamani=su_an
                )

                # 2. Doğrulanmış modeli veritabanı fonksiyonuna gönder
                insert_detection(dogrulanmis_veri)

                last_saved[nesne] = su_an

        # Görüntüyü ekrana bas
        rgb_frame = cv2.cvtColor(annotated_frame, cv2.COLOR_BGR2RGB)
        frame_window.image(rgb_frame, channels="RGB")

    cap.release()
else:
    st.info("Lütfen sol menüden bir kaynak seçip başlatın.")