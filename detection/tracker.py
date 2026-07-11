import cv2
import base64
import pika
from datetime import datetime
from schemas.validation import TespitVerisi
from connection.connection_rabbitmq import EXCHANGE_NAME


# detection/tracker.py - ŞU ŞEKİLDE OLMALI
def process_detected_objects(detected_this_frame, annotated_frame, channel, redis_client, metrics, cooldown_seconds):
    """
    Karede tespit edilen nesneleri işler, RabbitMQ'ya atar, sayacı artırır.
    """
    kayit_tetiklendi = False
    hedef_nesne = ""
    su_an = datetime.now()

    for nesne in detected_this_frame:
        if not redis_client.exists(nesne):
            _, buffer = cv2.imencode('.jpg', annotated_frame)
            resim_str = base64.b64encode(buffer).decode('utf-8')

            # SADECE METRICS KULLANIYORUZ
            metrics.nesne_artir(nesne)

            dogrulanmis_veri = TespitVerisi(
                nesne_adi=nesne,
                tespit_zamani=su_an,
                resim_base64=resim_str
            )
            mesaj_json = dogrulanmis_veri.model_dump_json()

            channel.basic_publish(
                exchange=EXCHANGE_NAME,
                routing_key='',
                body=mesaj_json,
                properties=pika.BasicProperties(delivery_mode=2)
            )

            # !!! BURAYI SİLDİK !!! TESPIT_SAYACI.labels(...) satırı artık yok

            redis_client.setex(nesne, cooldown_seconds, "1")

            kayit_tetiklendi = True
            hedef_nesne = nesne

    return kayit_tetiklendi, hedef_nesne