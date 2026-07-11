import pika
import json
from schemas.validation import TespitVerisi
from llm_manager import LLMManager
from connection.connection_rabbitmq import get_rabbitmq_channel, EXCHANGE_NAME
from connection.connection_redis import get_redis_client
import time

llm = LLMManager()
redis_client = get_redis_client()


def analiz_et(ch, method, properties, body):
    try:
        veri = TespitVerisi.model_validate_json(body)
        supheli_nesneler = ["knife", "mask", "gun", "person", "scissors"]

        if veri.nesne_adi in supheli_nesneler:
            print(f"🚨 [BEYİN AJANI] Şüpheli durum: {veri.nesne_adi}! Analiz başlatılıyor...")
            redis_client.set("agent_status_brain", f"🚨 Şüpheli: {veri.nesne_adi} analiz ediliyor...")

            prompt = f"Görüntüde {veri.nesne_adi} tespit edildi. Bu güvenlik açısından bir tehdit oluşturur mu? Yanıtını sadece 'TEHLİKELİ' veya 'GÜVENLİ' şeklinde ver ve kısa bir açıklama ekle."

            baslangic_zamani = time.time()

            analiz = llm.generate(prompt, image_base64=veri.resim_base64)

            bitis_zamani = time.time()
            gecen_sure = round(bitis_zamani - baslangic_zamani, 2)

            print(f"🧠 [BEYİN AJANI] LLM Kararı: {analiz} (Süre: {gecen_sure} saniye)")

            # Dashboard için süre ve mesajı birleştirip kaydet
            gosterilecek_mesaj = f"⏱️ **Yanıt Süresi:** {gecen_sure} saniye\n\n🧠 **Karar:** {analiz}"
            redis_client.set("agent_status_brain", gosterilecek_mesaj)

            # Grafana/Prometheus'un okuması için süreyi saf veri olarak kaydet
            redis_client.set("metric_llm_response_time", str(gecen_sure))

            if "TEHLİKELİ" in analiz.upper():
                print("🔥 [ALARM] Güvenlik ihlali tespit edildi! Protokoller başlatıldı.")

                alarm_paketi = {
                    "nesne_adi": veri.nesne_adi,
                    "mesaj": analiz,
                    "resim_base64": veri.resim_base64
                }

                # Sadece telegram_alerts kuyruğuna gönder (ch değişkeni callback'ten geliyor)
                ch.basic_publish(
                    exchange='',
                    routing_key='telegram_alerts',
                    body=json.dumps(alarm_paketi),
                    properties=pika.BasicProperties(
                        delivery_mode=2,  # Mesaj kalıcı olsun
                    )
                )

        else:
            redis_client.set("agent_status_brain", f"✅ {veri.nesne_adi} tespit edildi (Normal)")

        ch.basic_ack(delivery_tag=method.delivery_tag)
    except Exception as e:
        print(f"❌ [BEYİN AJANI] Hata: {e}")


def main():
    connection, channel = get_rabbitmq_channel()
    if channel is None: return

    result = channel.queue_declare(queue='', exclusive=True)
    queue_name = result.method.queue
    channel.queue_bind(exchange=EXCHANGE_NAME, queue=queue_name)

    channel.basic_consume(queue=queue_name, on_message_callback=analiz_et)

    print("🧠 [Beyin Ajanı] Başlatıldı. Analiz için hazır. CTRL+C ile durdurun.")
    channel.start_consuming()


if __name__ == '__main__':
    main()