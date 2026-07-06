from schemas.validation import TespitVerisi
from connection.database.operations import insert_detection
from connection.connection_rabbitmq import get_rabbitmq_channel, QUEUE_NAME


def isleme_fonksiyonu(ch, method, properties, body):
    try:
        mesaj_json = body.decode('utf-8')
        print(f"\n[RABBITMQ] Alındı: {mesaj_json}")

        gelen_veri = TespitVerisi.model_validate_json(mesaj_json)
        insert_detection(gelen_veri)

        ch.basic_ack(delivery_tag=method.delivery_tag)

    except Exception as e:
        print(f"Mesaj işlenirken hata oluştu: {e}")


def main():
    connection, channel = get_rabbitmq_channel()

    if channel is None:
        print("RabbitMQ bağlantısı kurulamadı. Çıkılıyor...")
        return

    # Sadece 1 mesaj alıp onu bitirmeden diğerini alma
    channel.basic_qos(prefetch_count=1)

    # Kuyruğu dinlemeye başla
    channel.basic_consume(queue=QUEUE_NAME, on_message_callback=isleme_fonksiyonu)

    print(f' [*] İşçi başlatıldı. "{QUEUE_NAME}" dinleniyor. Çıkmak için CTRL+C yapın.')
    channel.start_consuming()

if __name__ == '__main__':
    main()