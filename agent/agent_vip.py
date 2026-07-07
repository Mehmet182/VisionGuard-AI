import pika
from schemas.validation import TespitVerisi
from connection.connection_rabbitmq import get_rabbitmq_channel, EXCHANGE_NAME

HEDEF_NESNELER = ["cell phone", "backpack", "laptop",'person']


def isleme_fonksiyonu(ch, method, properties, body):
    try:
        mesaj_json = body.decode('utf-8')
        gelen_veri = TespitVerisi.model_validate_json(mesaj_json)

        if gelen_veri.nesne_adi in HEDEF_NESNELER:
            print(f"🎯 [VIP AJANI] HEDEF TESPİT EDİLDİ: {gelen_veri.nesne_adi.upper()}! Özel protokol başlatılıyor...")
            # Burada SMS atma veya farklı bir işlem yapılabilir
        else:
            # Hedef değilse sessizce geç
            pass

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

    print(f' 🎯 [VIP Ajanı] Başlatıldı. Sadece {HEDEF_NESNELER} aranıyor. Çıkmak için CTRL+C yapın.')
    channel.start_consuming()


if __name__ == '__main__':
    main()