import pika
from schemas.validation import TespitVerisi
from connection.database.operations import insert_detection
from connection.connection_rabbitmq import get_rabbitmq_channel, EXCHANGE_NAME


def isleme_fonksiyonu(ch, method, properties, body):
    try:
        mesaj_json = body.decode('utf-8')
        gelen_veri = TespitVerisi.model_validate_json(mesaj_json)

        # Veritabanına kaydet
        insert_detection(gelen_veri)
        print(f"💾 [DB AJANI] Veritabanına kaydedildi: {gelen_veri.nesne_adi}")

        ch.basic_ack(delivery_tag=method.delivery_tag)
    except Exception as e:
        print(f"Hata: {e}")


def main():
    connection, channel = get_rabbitmq_channel()
    if channel is None: return

    result = channel.queue_declare(queue='', exclusive=True)
    queue_name = result.method.queue
    channel.queue_bind(exchange=EXCHANGE_NAME, queue=queue_name)

    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(queue=queue_name, on_message_callback=isleme_fonksiyonu)

    print(' 💾 [Veritabanı Ajanı] Başlatıldı. Tüm verileri DB\'ye yazar. Çıkmak için CTRL+C yapın.')
    channel.start_consuming()


if __name__ == '__main__':
    main()