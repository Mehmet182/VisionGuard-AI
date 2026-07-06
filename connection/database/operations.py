import streamlit as st
from connection.database.connection import get_connection
from schemas.validation import TespitVerisi

def init_db():
    """Eğer tespitler tablosu yoksa veritabanında oluşturur."""
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS tespitler (
                id SERIAL PRIMARY KEY,
                nesne_adi VARCHAR(100) NOT NULL,
                tespit_zamani TIMESTAMP NOT NULL
            );
        """)
        conn.commit()
    except Exception as e:
        st.error(f"Tablo oluşturulurken hata: {e}")
    finally:
        if 'cur' in locals(): cur.close()
        if 'conn' in locals(): conn.close()


def insert_detection(veri: TespitVerisi):
    """Pydantic ile doğrulanmış veriyi veritabanına yazar."""
    try:
        conn = get_connection()
        cur = conn.cursor()

        # Pydantic modelinden verileri nokta (.) ile çekiyoruz
        cur.execute(
            "INSERT INTO tespitler (nesne_adi, tespit_zamani) VALUES (%s, %s);",
            (veri.nesne_adi, veri.tespit_zamani)
        )
        conn.commit()
        print(f"[DB LOG] Kaydedildi: {veri.nesne_adi} - {veri.tespit_zamani.strftime('%H:%M:%S')}")
    except Exception as e:
        print(f"Veri ekleme hatası: {e}")
    finally:
        if 'cur' in locals(): cur.close()
        if 'conn' in locals(): conn.close()