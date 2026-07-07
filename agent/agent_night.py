import pika
from datetime import datetime
from schemas.validation import TespitVerisi
from connection.connection_rabbitmq import get_rabbitmq_channel, EXCHANGE_NAME


def isleme_fonksiyonu(ch, method, properties, body):
    try:
        mesaj_json = body.decode('utf-8')
        gelen_veri = TespitVerisi.model_validate_json(mesaj_json)

        tespit_saati = gelen_veri.tespit_zamani.time()

        # Şartımız: Saat 22:00'den büyük veya 06:00'dan küçük mü?
        if tespit_saati.hour >= 22 or tespit_saati.hour < 6:
            print(
                f"🚨 [GECE BEKÇİSİ] UYARI! Mesai dışı hareket tespit edildi: {gelen_veri.nesne_adi} ({tespit_saati.strftime('%H:%M:%S')})")
        else:
            print(
                f"😴 [GECE BEKÇİSİ] Gündüz saati ({tespit_saati.strftime('%H:%M:%S')}). Her şey yolunda, uyumaya devam.")

        ch.basic_ack(delivery_tag=method.delivery_tag)
    except Exception as e:
        print(f"Hata: {e}")


def main():
    connection, channel = get_rabbitmq_channel()
    if channel is None: return

    # 1. Ajan için özel, geçici bir kutu (kuyruk) oluşturur
    result = channel.queue_declare(queue='', exclusive=True)
    queue_name = result.method.queue

    # 2. Bu kutuyu ana santrale (fanout exchange) bağlar
    channel.queue_bind(exchange=EXCHANGE_NAME, queue=queue_name)

    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(queue=queue_name, on_message_callback=isleme_fonksiyonu)

    print(' 🦉 [Gece Bekçisi Ajanı] Başlatıldı. Sadece mesai dışı uyarır. Çıkmak için CTRL+C yapın.')
    channel.start_consuming()


if __name__ == '__main__':
    main()