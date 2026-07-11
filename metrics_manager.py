from prometheus_client import Counter, Gauge, start_http_server, CollectorRegistry


class MetricsManager:
    def __init__(self, port=8000):
        # Yeni bir kayıt defteri oluştur (Çakışmayı önlemek için)
        self.registry = CollectorRegistry()

        try:
            start_http_server(port, registry=self.registry)
        except Exception:
            pass

        # Metrikleri bu özel kayıt defterine bağla
        self.nesne_sayaci = Counter(
            'tespit_edilen_nesne_toplam',
            'Nesne türüne göre toplam sayı',
            ['nesne_turu'],
            registry=self.registry
        )

        self.fps_gostergesi = Gauge(
            'sistem_fps',
            'Sistemin anlık FPS değeri',
            registry=self.registry
        )

        self.llm_suresi_gostergesi = Gauge(
            'llm_yanit_suresi_saniye',
            'Beyin ajanı son yanıt süresi',
            registry=self.registry
        )

    def nesne_artir(self, nesne_turu):
        self.nesne_sayaci.labels(nesne_turu=nesne_turu).inc()

    def fps_guncelle(self, fps_degeri):
        self.fps_gostergesi.set(fps_degeri)

    def llm_suresi_guncelle(self, sure):
        self.llm_suresi_gostergesi.set(sure)