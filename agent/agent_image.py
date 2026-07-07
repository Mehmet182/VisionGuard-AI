import pika
import base64
import cv2
import numpy as np
import os
from schemas.validation import TespitVerisi
from connection.connection_rabbitmq import get_rabbitmq_channel, EXCHANGE_NAME
from connection.connection_redis import get_redis_client

# Fotoğrafların kaydedileceği klasörü oluştur (Yoksa otomatik açar)
KLASOR = "yakalanan_kareler"
if not os.path.exists(KLASOR):
    os.makedirs(KLASOR)

redis_client = get_redis_client()


def isleme_fonksiyonu(ch, method, properties, body):
    try:
        mesaj_json = body.decode('utf-8')
        gelen_veri = TespitVerisi.model_validate_json(mesaj_json)

        if gelen_veri.resim_base64:
            resim_verisi = base64.b64decode(gelen_veri.resim_base64)
            np_dizisi = np.frombuffer(resim_verisi, np.uint8)
            resim = cv2.imdecode(np_dizisi, cv2.IMREAD_COLOR)

            saat_formatli = gelen_veri.tespit_zamani.strftime('%H-%M-%S')
            dosya_adi = f"{KLASOR}/{gelen_veri.nesne_adi}_{saat_formatli}.jpg"
            cv2.imwrite(dosya_adi, resim)

            mesaj = f"📸 Kaydedildi: {gelen_veri.nesne_adi} ({saat_formatli})"
            print(f"[FOTOĞRAFÇI AJAN] {mesaj}")

            if redis_client:
                redis_client.set("agent_status_image", mesaj)
                redis_client.set("agent_status_image_data", gelen_veri.resim_base64)

        ch.basic_ack(delivery_tag=method.delivery_tag)
    except Exception as e:
        print(f"Hata: {e}")


def main():
    connection, channel = get_rabbitmq_channel()
    if channel is None: return

    result = channel.queue_declare(queue='', exclusive=True)
    queue_name = result.method.queue
    channel.queue_bind(exchange=EXCHANGE_NAME, queue=queue_name)

    channel.basic_consume(queue=queue_name, on_message_callback=isleme_fonksiyonu)

    print(' 📸 [Fotoğrafçı Ajan] Başlatıldı. Tespit edilenleri fotoğraflar. Çıkmak için CTRL+C yapın.')
    channel.start_consuming()


if __name__ == '__main__':
    main()