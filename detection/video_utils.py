import os
import time
import cv2
import json
import pika
import streamlit as st
import tempfile

def get_camera_stream(source):
    """Kullanıcının seçtiği kaynağa göre video yakalayıcıyı döndürür."""
    cap = None

    if source == "PC Kamera":
        if st.sidebar.checkbox("Kamerayı Başlat"):
            cap = cv2.VideoCapture(0)

    elif source == "IP Kamera":
        ip_url = st.sidebar.text_input("IP Kamera URL'si:", "http://192.168.1.100:8080/video")
        if st.sidebar.checkbox("IP Kamerayı Başlat") and ip_url:
            cap = cv2.VideoCapture(ip_url)

    elif source == "Video Yükle":
        uploaded_file = st.sidebar.file_uploader("Video Dosyası Yükle", type=['mp4', 'avi', 'mov', 'mkv'])
        if uploaded_file is not None:
            if st.sidebar.checkbox("Videoyu Oynat"):
                tfile = tempfile.NamedTemporaryFile(delete=False)
                tfile.write(uploaded_file.read())
                cap = cv2.VideoCapture(tfile.name)

    return cap

def record_and_dispatch_evidence(kare_listesi, nesne_ismi, mq_channel, redis_client):
    """
    Geçmiş 3 saniyelik kareleri birleştirip mp4 yapar.
    Ollama'nın analizini bekler, eğer tehlikeliyse RabbitMQ'ya atar, değilse videoyu siler.
    """
    try:
        # Yeni medya klasör yapımıza göre yolu güncelledik
        os.makedirs("media/kanitlar", exist_ok=True)
        dosya_adi = f"media/kanitlar/video_{nesne_ismi}_{int(time.time())}.mp4"

        # 1. Videoyu oluştur ve kaydet
        height, width, _ = kare_listesi[0].shape
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(dosya_adi, fourcc, 30.0, (width, height))

        for k in kare_listesi:
            out.write(k)
        out.release()

        # 2. Ollama'nın karar vermesini bekliyoruz
        print(f"⏳ [KAMERA] {nesne_ismi} için Ollama'nın analizi bekleniyor (Maks 40 saniye)...")
        tehlike_onaylandi = False

        for _ in range(20):  # 20 döngü x 2 saniye = 40 saniye bekleme hakkı
            time.sleep(2)
            brain_data = redis_client.get("agent_status_brain")
            if brain_data:
                text_data = brain_data.decode('utf-8') if isinstance(brain_data, bytes) else brain_data
                if "TEHLİKELİ" in text_data.upper():
                    tehlike_onaylandi = True
                    break  # Tehlike onaylandığı an beklemeyi bırak ve aşağı geç!

        # 3. Çıkan sonuca göre aksiyon al (Tekrarlayan kodlar silindi)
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
            print(f"🎬 [KAMERA] TEHLİKE ONAYLANDI! Kanıt videosu RabbitMQ'ya fırlatılıyor: {dosya_adi}")
        else:
            # GÜVENLİ VEYA ZAMAN AŞIMI -> Videoyu çöpe at, diski doldurma
            print(f"🗑️ [KAMERA] LLM 'Güvenli' buldu veya süre doldu. Video siliniyor: {dosya_adi}")
            if os.path.exists(dosya_adi):
                os.remove(dosya_adi)

    except Exception as e:
        print(f"❌ Video kayıt/kontrol hatası: {e}")