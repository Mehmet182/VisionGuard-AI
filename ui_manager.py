import streamlit as st
import base64
import json


class UIManager:
    def __init__(self):
        # Arayüz yer tutucularını sınıfın hafızasına alıyoruz
        st.markdown("### 📸 Son Yakalanan Hedef")
        self.kutu_resim = st.empty()
        st.markdown("---")
        st.markdown("### 🕵️‍♂️ Canlı Ajan Panosu")

        col1, col2 = st.columns(2)
        self.kutu_vip = col1.empty()
        self.kutu_db = col2.empty()

        col3, col4 = st.columns(2)
        self.kutu_gece = col3.empty()
        self.kutu_istatistik = col4.empty()

        self.kutu_beyin = st.empty()
        st.markdown("---")

    def _decode(self, data, default="Bekleniyor..."):
        """Gelen verinin tipine göre güvenli çeviri yapar."""
        if data is None:
            return default
        if isinstance(data, bytes):
            return data.decode('utf-8')
        return str(data)

    def update_dashboard(self, redis_client):
        """Tüm panoyu Redis verileriyle tek hamlede günceller."""

        # VIP Ajanı
        vip_text = self._decode(redis_client.get("agent_status_vip"))
        self.kutu_vip.error(f"🎯 **VIP Ajanı**\n\n{vip_text}")

        # DB Ajanı
        db_text = self._decode(redis_client.get("agent_status_db"))
        self.kutu_db.success(f"💾 **DB Ajanı**\n\n{db_text}")

        # Gece Bekçisi
        night_text = self._decode(redis_client.get("agent_status_night"))
        self.kutu_gece.info(f"🦉 **Gece Bekçisi**\n\n{night_text}")

        # İstatistik Ajanı
        counter_data = redis_client.get("agent_status_counter")
        if counter_data:
            try:
                stats_text = self._decode(counter_data)
                stats = json.loads(stats_text)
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
                # b64decode hem str hem bytes kabul eder
                self.kutu_resim.image(base64.b64decode(resim_data), caption="🚨 Yakalanan Son Hedef")
            except:
                pass

        # Beyin Ajanı
        brain_data = redis_client.get("agent_status_brain")
        if brain_data:
            text = self._decode(brain_data)
            if "TEHLİKELİ" in text.upper():
                self.kutu_beyin.error(f"🧠 **Beyin**\n\n{text}")
            else:
                self.kutu_beyin.info(f"🧠 **Beyin**\n\n{text}")
        else:
            self.kutu_beyin.info("🧠 **Beyin**\n\nAnaliz bekleniyor...")