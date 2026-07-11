import psycopg2
import os

def get_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        user=os.getenv("DB_USER", "admin"),
        password=os.getenv("DB_PASSWORD", "password123"),
        dbname=os.getenv("DB_NAME", "alarmSystem")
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