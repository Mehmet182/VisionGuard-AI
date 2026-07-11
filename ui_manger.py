import streamlit as st
import base64
import json


class UIManager:
    def __init__(self):
        # Sınıf başlatıldığında arayüzü bir kez çizer
        st.markdown("### 📸 Son Yakalanan Hedef")
        self.kutu_resim = st.empty()
        st.markdown("---")
        st.markdown("### 🕵️‍♂️ Canlı Ajan Panosu (Microservices Dashboard)")

        col1, col2 = st.columns(2)
        self.kutu_vip = col1.empty()
        self.kutu_db = col2.empty()

        col3, col4 = st.columns(2)
        self.kutu_gece = col3.empty()
        self.kutu_istatistik = col4.empty()

        self.kutu_beyin = st.empty()
        st.markdown("---")

    def update_dashboard(self, redis_client):
        """Tüm panoyu Redis verileriyle tek hamlede günceller."""

        # VIP Ajanı
        vip_data = redis_client.get("agent_status_vip") or b"Bekleniyor..."
        self.kutu_vip.error(f"🎯 **VIP Ajanı**\n\n{vip_data.decode('utf-8')}")

        # DB Ajanı
        db_data = redis_client.get("agent_status_db") or b"Bekleniyor..."
        self.kutu_db.success(f"💾 **DB Ajanı**\n\n{db_data.decode('utf-8')}")

        # Gece Bekçisi
        night_data = redis_client.get("agent_status_night") or b"Bekleniyor..."
        self.kutu_gece.info(f"🦉 **Gece Bekçisi**\n\n{night_data.decode('utf-8')}")

        # İstatistik Ajanı
        counter_data = redis_client.get("agent_status_counter")
        if counter_data:
            try:
                stats = json.loads(counter_data.decode('utf-8'))
                stats_str = "\n".join([f"- {k.capitalize()}: **{v}**" for k, v in stats.items()])
                self.kutu_istatistik.warning(f"📊 **İstatistik Ajanı**\n\n{stats_str}")
            except:
                self.kutu_istatistik.warning("📊 **İstatistik Ajanı**\n\nVeri okunamadı.")
        else:
            self.kutu_istatistik.warning("📊 **İstatistik Ajanı**\n\nBekleniyor...")

        # Fotoğrafçı Ajan
        resim_data = redis_client.get("agent_status_image_data")
        if resim_data:
            try:
                self.kutu_resim.image(base64.b64decode(resim_data), caption="🚨 Yakalanan Son Hedef")
            except:
                pass

        # Beyin Ajanı
        brain_data = redis_client.get("agent_status_brain")
        if brain_data:
            text = brain_data.decode('utf-8')
            if "TEHLİKELİ" in text.upper():
                self.kutu_beyin.error(f"🧠 **Beyin**\n\n{text}")
            else:
                self.kutu_beyin.info(f"🧠 **Beyin**\n\n{text}")