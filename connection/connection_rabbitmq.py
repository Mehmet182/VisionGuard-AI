import pika

# RabbitMQ Ayarları
RABBITMQ_HOST = 'localhost'
RABBITMQ_PORT = 5672
RABBITMQ_USER = 'admin'
RABBITMQ_PASS = 'password123'
QUEUE_NAME = 'alarm_kuyrugu'

EXCHANGE_NAME = 'yolo_santral'

def get_rabbitmq_channel():
    """RabbitMQ bağlantısı kurar, bağlantı ve kanalı döndürür."""
    try:
        credentials = pika.PlainCredentials(RABBITMQ_USER, RABBITMQ_PASS)
        parameters = pika.ConnectionParameters(RABBITMQ_HOST, RABBITMQ_PORT, '/', credentials)

        connection = pika.BlockingConnection(parameters)
        channel = connection.channel()

        # Kuyruğu oluştur (Eğer yoksa yaratır, varsa olanı kullanır)
        # channel.queue_declare(queue=QUEUE_NAME, durable=True)
        channel.exchange_declare(exchange=EXCHANGE_NAME, exchange_type='fanout')

        return connection, channel
    except Exception as e:
        print(f"RabbitMQ Bağlantı Hatası: {e}")
        return None, None