from mcp.server.fastmcp import FastMCP
from connection.database.connection import get_connection
import json

# MCP Sunucusunu başlatıyoruz
mcp = FastMCP("VisionGuard_Server")


@mcp.tool()
def get_daily_summary() -> str:
    """Tüm zamanların veya bugünün toplam nesne tespit istatistiklerini özetler."""
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
                    SELECT nesne_adi, COUNT(*) as adet
                    FROM tespitler
                    GROUP BY nesne_adi
                    ORDER BY adet DESC;
                    """)
        results = cur.fetchall()

        summary = "Genel Tespit Özeti:\n"
        for row in results:
            summary += f"- {row[0]}: {row[1]} adet\n"

        cur.close()
        conn.close()
        return summary
    except Exception as e:
        return f"Veritabanı hatası (Özet): {e}"


@mcp.tool()
def get_detailed_statistics() -> str:
    """Tespitleri saat saat gruplayarak detaylı raporlar. Hangi saatte ne kadar hareketlilik olduğunu gösterir."""
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
                    SELECT EXTRACT(HOUR FROM tespit_zamani) as saat,
                           nesne_adi,
                           COUNT(*)                         as adet
                    FROM tespitler
                    GROUP BY saat, nesne_adi
                    ORDER BY saat ASC;
                    """)
        results = cur.fetchall()

        report = "Saatlik Tespit Raporu (Saat - Nesne - Adet):\n"
        for row in results:
            report += f"- Saat {int(row[0]):02d}:00'de {row[1]} (Adet: {row[2]})\n"

        cur.close()
        conn.close()
        return report
    except Exception as e:
        return f"Veritabanı hatası (Detaylı): {e}"


@mcp.tool()
def get_recent_activity() -> str:
    """Sistemde en son kaydedilen 5 tespiti getirir."""
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
                    SELECT nesne_adi, tespit_zamani
                    FROM tespitler
                    ORDER BY tespit_zamani DESC LIMIT 5;
                    """)
        results = cur.fetchall()

        log = "Son 5 Tespit:\n"
        for row in results:
            log += f"- {row[0]} -> {row[1].strftime('%H:%M:%S')}\n"

        cur.close()
        conn.close()
        return log
    except Exception as e:
        return f"Veritabanı hatası (Son aktiviteler): {e}"


if __name__ == "__main__":
    # Sunucuyu stdio (standart giriş/çıkış) üzerinden başlat
    mcp.run(transport='stdio')