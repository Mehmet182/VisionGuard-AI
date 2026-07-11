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
from detection.video_utils import record_and_dispatch_evidence ,get_camera_stream
from detection.tracker import process_detected_objects
from ui_manager import UIManager

FPS = 30
GECMIS_SANIYE = 3
frame_buffer = deque(maxlen=FPS * GECMIS_SANIYE)

st.title("YOLOv26 + PostgreSQL Modüler Takip Sistemi")
init_db()
model = load_yolo_model()
ui = UIManager()


# Prometheus Sayacı
@st.cache_resource
def baslat_prometheus_sayaci():
    try:
        start_http_server(8000)
    except:
        pass
    return Counter('tespit_edilen_toplam_nesne', 'Yakalanan toplam nesne sayısı', ['nesne_turu'])


TESPIT_SAYACI = baslat_prometheus_sayaci()

# Arayüz ve Kamera Başlatma
st.sidebar.title("Görüntü Ayarları")
source = st.sidebar.radio("Görüntü Kaynağı Seçin:", ("PC Kamera", "IP Kamera", "Video Yükle"))
cooldown_seconds = st.sidebar.slider("Aynı nesneyi kaydetme sıklığı (Saniye):", 1, 10, 3)

frame_window = st.empty()

# Kamerayı başlat
cap = get_camera_stream(source)
is_running = cap is not None and cap.isOpened()

if is_running:
    connection, channel = get_rabbitmq_channel()
    redis_client = get_redis_client()

    if channel and redis_client:
        st.success("Sistem hazır. Takip başladı...")

        # Kamera değişkenleri
        kayit_yapiliyor = False
        kaydedilecek_kare_sayisi = 0
        kayit_kareleri = []
        hedef_nesne = ""
        son_guncelleme_zamani = time.time()

        while is_running:
            success, frame = cap.read()
            if not success: break

            frame_buffer.append(frame.copy())

            # Kayıt işlemi
            if kayit_yapiliyor:
                kayit_kareleri.append(frame.copy())
                kaydedilecek_kare_sayisi -= 1
                if kaydedilecek_kare_sayisi <= 0:
                    kayit_yapiliyor = False
                    threading.Thread(
                        target=record_and_dispatch_evidence,
                        args=(kayit_kareleri, hedef_nesne, channel, redis_client)  # redis_client eklendi!
                    ).start()

            # Tespit ve İzleme
            annotated_frame, detected_this_frame = process_frame(model, frame)
            kayit_tetiklendi, hedef = process_detected_objects(
                detected_this_frame, annotated_frame, channel, redis_client,
                TESPIT_SAYACI, cooldown_seconds
            )
            if kayit_tetiklendi:
                kayit_yapiliyor = True
                kaydedilecek_kare_sayisi = FPS * 3
                kayit_kareleri = list(frame_buffer)
                hedef_nesne = hedef

            # Ekran güncelleme
            frame_window.image(cv2.cvtColor(annotated_frame, cv2.COLOR_BGR2RGB), channels="RGB")

            # UI Güncelleme (0.5 sn)
            if time.time() - son_guncelleme_zamani > 0.5:
                son_guncelleme_zamani = time.time()
                ui.update_dashboard(redis_client)

        cap.release()
        if connection: connection.close()
    else:
        st.error("RabbitMQ veya Redis bağlantısı başarısız!")
else:
    st.info("Lütfen kamera kaynağını seçin ve başlatın.")