import redis
import os

REDIS_HOST = os.getenv('REDIS_HOST', 'localhost')
REDIS_PORT = int(os.getenv('REDIS_PORT', 6379))

def get_redis_client():
    try:
        # decode_responses=True gelen verinin byte değil string olmasını sağlar
        client = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, db=0, decode_responses=True)
        # Bağlantıyı test et
        client.ping()
        return client
    except Exception as e:
        print(f"Redis Bağlantı Hatası: {e}")
        return None