import cv2
import base64
import pika
from datetime import datetime
from schemas.validation import TespitVerisi
from connection.connection_rabbitmq import EXCHANGE_NAME

def process_detected_objects(detected_this_frame, annotated_frame, channel, redis_client, TESPIT_SAYACI, cooldown_seconds):
    """
    Karede tespit edilen nesneleri işler, RabbitMQ'ya atar, sayacı artırır.
    Eğer yeni bir nesne bulunduysa, video kaydını başlatması için app.py'ye sinyal gönderir.
    """
    kayit_tetiklendi = False
    hedef_nesne = ""
    su_an = datetime.now()

    for nesne in detected_this_frame:
        # Eğer bu nesne Redis'te yoksa (ilk kez görülüyorsa veya süresi dolmuşsa)
        if not redis_client.exists(nesne):
            # 1. Resmi Base64 formatına çevir
            _, buffer = cv2.imencode('.jpg', annotated_frame)
            resim_str = base64.b64encode(buffer).decode('utf-8')

            # 2. Doğrula ve JSON'a çevir
            dogrulanmis_veri = TespitVerisi(
                nesne_adi=nesne,
                tespit_zamani=su_an,
                resim_base64=resim_str
            )
            mesaj_json = dogrulanmis_veri.model_dump_json()

            # 3. RabbitMQ Santraline (Fanout) Gönder
            channel.basic_publish(
                exchange=EXCHANGE_NAME,
                routing_key='',
                body=mesaj_json,
                properties=pika.BasicProperties(delivery_mode=2)
            )

            # 4. Grafana'ya Etiketi Gönder
            TESPIT_SAYACI.labels(nesne_turu=nesne).inc()

            # 5. Redis'e tekrar tespit edilme süresini (cooldown) yaz
            redis_client.setex(nesne, cooldown_seconds, "1")

            # 6. app.py'nin video kaydını başlatması için sinyal ver
            kayit_tetiklendi = True
            hedef_nesne = nesne

    # İşlem bittiğinde app.py'ye "Kayıt başlasın mı? Başlayacaksa nesne ne?" bilgisini döndür
    return kayit_tetiklendi, hedef_nesne