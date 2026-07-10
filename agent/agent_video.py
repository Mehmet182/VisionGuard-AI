import pika
import json
import requests
import os
from dotenv import load_dotenv
from connection.connection_rabbitmq import get_rabbitmq_channel

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")


def video_gonder(ch, method, properties, body):
    try:
        veri = json.loads(body)
        video_yolu = veri.get("video_yolu")
        nesne = veri.get("nesne_adi")

        print(f"🎥 [VİDEO AJANI] {nesne} için hareketli kanıt alındı! Telegram'a yükleniyor...")

        if not os.path.exists(video_yolu):
            print(f"❌ [VİDEO AJANI] Video dosyası bulunamadı: {video_yolu}")
            ch.basic_ack(delivery_tag=method.delivery_tag)
            return

        # Telegram API'sine Videoyu Gönder
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendVideo"
        mesaj_metni = f"🎥 **HAREKETLİ KANIT (VİDEO)**\n🚨 Tespit: {nesne.upper()}\nOlay anının geçmiş ve gelecek 3 saniyesi ektedir."

        # Videoyu oku ve gönder
        with open(video_yolu, 'rb') as video_dosyasi:
            files = {'video': video_dosyasi}
            data = {'chat_id': TELEGRAM_CHAT_ID, 'caption': mesaj_metni, 'parse_mode': 'Markdown'}

            response = requests.post(url, data=data, files=files)

            if response.status_code == 200:
                print("✅ [VİDEO AJANI] Video başarıyla telefona gönderildi!")

                # İsteğe bağlı: Gönderdikten sonra bilgisayarda yer kaplamaması için videoyu sil
                # os.remove(video_yolu)
            else:
                print(f"❌ [VİDEO AJANI] Yükleme hatası: {response.text}")

        # İşlem bitti, kuyruğa onay ver
        ch.basic_ack(delivery_tag=method.delivery_tag)

    except Exception as e:
        print(f"❌ [VİDEO AJANI] Kritik Hata: {e}")


def main():
    connection, channel = get_rabbitmq_channel()
    if channel is None: return

    # Video alarmları için yepyeni bir santral hattı açıyoruz
    channel.queue_declare(queue='video_alerts', durable=True)
    channel.basic_consume(queue='video_alerts', on_message_callback=video_gonder)

    print("🎥 [Video Ajanı] Başlatıldı. Kanıt videoları bekleniyor... Çıkmak için CTRL+C")
    channel.start_consuming()


if __name__ == '__main__':
    main()