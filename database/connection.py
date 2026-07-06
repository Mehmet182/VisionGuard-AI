import psycopg2

# Ayarlar
DB_HOST = "localhost"
DB_PORT = "5432"
DB_NAME = "alarmSystem"
DB_USER = "admin"
DB_PASS = "password123"

def get_connection():
    """Diğer dosyalardan çağrıldığında hazır bir DB bağlantısı verir."""
    return psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASS
    )

def check_connection():
    """Bağlantı var mı yok mu kontrol eder (Senin yazdığın kısım)."""
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute('SELECT version()')
        print("Bağlantı Başarılı! Versiyon:", cur.fetchone())
        cur.close()
        conn.close()
        return True
    except Exception as e:
        print(f"Bağlantı Hatası: {e}")
        return False