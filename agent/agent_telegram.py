import pika
import json
import base64
import requests
import os
from dotenv import load_dotenv
from connection.connection_rabbitmq import get_rabbitmq_channel

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")


def telegram_gonder(ch, method, properties, body):
    try:
        # Beyin ajanından gelen alarm verisini çöz
        alarm_verisi = json.loads(body)

        nesne = alarm_verisi.get("nesne_adi")
        rapor = alarm_verisi.get("mesaj")
        resim_b64 = alarm_verisi.get("resim_base64")

        print(f"📱 [TELEGRAM AJANI] {nesne} için alarm alındı, telefona iletiliyor...")

        # Base64'ü resim dosyasına (bytes) çevir
        resim_bytes = base64.b64decode(resim_b64)

        # Telegram API'sine gönder
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendPhoto"

        # Rapor çok uzunsa keselim ki Telegram hata vermesin (Caption limiti 1024 karakterdir)
        kisa_rapor = rapor[:1000] if len(rapor) > 1000 else rapor
        mesaj_metni = f"🚨 GÜVENLİK ALARMI 🚨\n\nTespit: {nesne.upper()}\n\n🤖 Yapay Zeka Raporu:\n{kisa_rapor}"

        files = {'photo': ('alarm.jpg', resim_bytes, 'image/jpeg')}
        data = {'chat_id': TELEGRAM_CHAT_ID, 'caption': mesaj_metni}

        response = requests.post(url, data=data, files=files)

        if response.status_code == 200:
            print("✅ [TELEGRAM AJANI] Mesaj başarıyla telefona gönderildi!")
        else:
            print(f"❌ [TELEGRAM AJANI] Gönderim hatası: {response.text}")

        # RabbitMQ'ya mesajı başarıyla işlediğimizi bildir
        ch.basic_ack(delivery_tag=method.delivery_tag)

    except Exception as e:
        print(f"❌ [TELEGRAM AJANI] Kritik Hata: {e}")


def main():
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print("❌ [TELEGRAM AJANI] .env dosyasında Token veya Chat ID eksik! Ajan durduruluyor.")
        return

    connection, channel = get_rabbitmq_channel()
    if channel is None: return

    # Telegram için özel bir kuyruk (Kamera yayını değil, sadece alarm yayını)
    channel.queue_declare(queue='telegram_alerts', durable=True)

    channel.basic_consume(queue='telegram_alerts', on_message_callback=telegram_gonder)

    print("📱 [Telegram Ajanı] Başlatıldı. Acil durum mesajları bekleniyor. Çıkmak için CTRL+C")
    channel.start_consuming()


if __name__ == '__main__':
    main()