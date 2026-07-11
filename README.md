# 🛡️ VisionGuard AI: Akıllı Gözetim ve Ajan Sistemi

VisionGuard AI, YOLO tabanlı nesne tespiti, yapay zeka ajanları (CrewAI), Model Context Protocol (MCP) ve mikroservis mimarisini birleştiren gelişmiş bir güvenlik ve gözetim platformudur. Görüntü işleme, veri depolama, mesaj kuyrukları ve metrik takibi tamamen Docker üzerinden izole edilmiş konteynerlerde çalışır.

## 🚀 Özellikler
- **Gerçek Zamanlı Nesne Tespiti**: YOLO modeli ile kameradan veya videodan anlık nesne/kişi takibi.
- **Yapay Zeka Ajanları (AI Agents)**: MCP altyapısıyla desteklenen (Gece Bekçisi, VIP Takip, Telegram Bildirim vb.) 8 farklı otonom ajan.
- **Mikroservis Mimarisi**: RabbitMQ ve Redis destekli hızlı olay işleme (Worker) yapısı.
- **Detaylı İzleme**: Prometheus ve Grafana üzerinden anlık sistem metrikleri (FPS, LLM yanıt süreleri).
- **Esnek LLM Desteği**: İster yerel (Ollama - Gemma/Llama vb.), ister bulut tabanlı (Google Gemini) yapay zeka modelleriyle çalışma.
- **Telegram Entegrasyonu**: Belirlenen durumlarda Telegram botu üzerinden anlık uyarı mesajları gönderme.

---

## 🧠 Kullanılan Teknolojiler ve Sistem Mantığı

Sistem, görüntü işlemenin (YOLO) hızını kesmemek ve yapay zekanın (LLM) ağır analizlerini asenkron yapmak üzerine kurulu bir mimariye sahiptir.

1. **YOLO (Ultralytics)**: Sistemin "Gözü"dür. Kameradan veya videodan gelen kareleri anlık inceler ve nesneleri bulur.
2. **RabbitMQ (Mesaj Kuyruğu)**: YOLO bir nesne bulduğunda bunu doğrudan veritabanına yazmak sistemi yavaşlatır (FPS düşer). Bunun yerine tespit verisi bir "mesaj" olarak RabbitMQ'ya fırlatılır ve YOLO hiç beklemeden bir sonraki kareye geçer.
3. **Worker (İşçi Servis)**: Sistemin "Kas gücü"dür. RabbitMQ'ya gelen yüzlerce mesajı sırayla alır ve PostgreSQL veritabanına yazar. Bu sayede veritabanı yükü dengelenir.
4. **PostgreSQL**: Kalıcı bellektir. Tüm geçmiş tespitler, zaman damgaları ve koordinatlarla burada saklanır.
5. **Redis**: Hızlı geçici bellektir. Arayüzde (Dashboard) anlık olarak gösterilecek "Son durum" verileri veya "LLM yanıt süresi" gibi metrikler burada tutulur. Çok hızlı olduğu için sistemi yormaz.
6. **Prometheus & Grafana**: Sistemin "Nabzını" tutar. Kod içine gömülmüş metrikler sayesinde; sistemin anlık FPS değeri, LLM'in kaç saniyede tepki verdiği ve tespit edilen toplam nesne sayısı saniyesi saniyesine görselleştirilir.
7. **MCP (Model Context Protocol) & CrewAI**: Sistemin "Beyni"dir. Otonom ajanlar bu protokol sayesinde veritabanına kendi başlarına bağlanır, verileri analiz eder (örn: "Son 1 saatte kaç kişi girdi?") ve güvenlik raporu üreterek size Telegram'dan gönderir.

### 🕵️‍♂️ Olay Değerlendirme ve Telegram Bildirim Süreci
Sistem sadece "bir nesne gördüm" deyip geçmez; karmaşık bir olay değerlendirme mekanizmasına sahiptir:
* **1. Görsel Kanıt Toplama:** YOLO olağandışı bir hareketlilik tespit ettiğinde, sistem otomatik olarak o anın **fotoğrafını (kare)** ve olay anının **kısa bir video kaydını** belleğe alır.
* **2. Yapay Zeka (LLM) Analizi:** Toplanan görsel kanıtlar ve veritabanındaki kayıtlar Büyük Dil Modeline (Gemini veya Ollama) gönderilir. LLM bu verileri mantıksal bir süzgeçten geçirir, durumu değerlendirir ve bir tehdit unsuru olup olmadığına karar verir.
* **3. Ayrı Ayrı Kanıt Sunumu:** Eğer durum kullanıcıya bildirilecek bir olaysa, Telegram botu devreye girer. Size sadece basit bir metin atılmaz; **olayın detaylı AI analizi**, **olay anının net fotoğrafı** ve **olayın video kaydı** Telegram üzerinden size *ayrı ayrı* gönderilir. Böylece durumu kendi gözlerinizle videodan teyit edebilirsiniz.

### 📊 Grafana İzleme Paneli (Sistem Metrikleri)
*(Not: Lütfen gönderdiğiniz Grafana görselini proje klasörünüzün içine `grafana_dashboard.png` adıyla kaydedin, görsel aşağıda görünecektir.)*

![Grafana Dashboard Sistem Metrikleri](grafana_dashboard.png)

---

## 🌟 Kurumsal Mimari ve Modern Geliştirme Standartları (Neden Farklı?)
VisionGuard AI sadece bir "YOLO scripti" değil, kurumsal ölçekte canlıya alınmaya hazır (production-ready) modern bir yazılım mimarisi şaheseridir. Geliştirme sürecinde en son endüstri standartları uygulanmıştır:

* 🛡️ **Pydantic ile Kusursuz Tip Güvenliği**: Görüntü işlemeden çıkan veriler (tespit edilen nesne, koordinat, güven skoru vb.) veritabanına veya kuyruğa atılmadan önce **Pydantic** modellerinden geçer. Bu sayede hatalı, eksik veya bozuk verilerin sistemi çökertmesi %100 engellenmiş, "Type-Safe" bir veri akışı sağlanmıştır.
* 🚀 **Olay Güdümlü Mikroservisler (Event-Driven)**: Ağır GPU/CPU işlemleri (YOLO) ile veritabanı okuma/yazma işlemleri birbirine yapışık değildir (decoupled). **RabbitMQ** sayesinde asenkron çalışırlar. YOLO modeli hiçbir zaman veritabanı sorgusunu beklemez; mesajı fırlatır ve anında yeni kareyi işlemeye geçer.
* ⚡ **Redis ile Sub-Milisaniye Önbellekleme**: Kullanıcı arayüzünün (Dashboard) her saniye veritabanını sorgulayıp sistemi yormaması için, anlık istatistikler ve LLM metrikleri **Redis** üzerinde tutulur. Bu, arayüzün akıcı (real-time) çalışmasını sağlar.
* 🧠 **Agentic AI (Ajan Mimarisi)**: Standart sistemler kural tabanlı (if-else) çalışırken, bu proje **CrewAI ve MCP** kullanarak kendi kendine düşünen, duruma göre inisiyatif alan ve veriyi yorumlayan "Güvenlik Görevlileri" (Agents) yaratır.
* 🔄 **Hibrit ve Agnostik LLM Mimarisi (Vendor Lock-in Yok)**: Güvenlik verilerinin gizliliği kurumlar için kritik olduğundan, sistem tek bir sağlayıcıya bağımlı değildir. Hassas projeler için tamamen kapalı devre ve internetsiz çalışabilen **Ollama (Lokal LLM)** seçeneği sunarken, yüksek kapasiteli ve karmaşık mantık yürütme gerektiren durumlar için **Google Gemini (Cloud LLM)** API'sine sadece `.env` dosyasındaki tek bir kelimeyi değiştirerek anında geçiş yapılabilir.
* 📈 **Enterprise-Grade Gözlemlenebilirlik**: Sistemin sağlığı kör uçuşa bırakılmaz. **Prometheus ve Grafana** entegrasyonu sayesinde FPS düşüşleri, LLM yanıt gecikmeleri (latency) ve donanım darboğazları kurumsal bir sistem yöneticisi ekranından anlık izlenir.

---

## 📂 Proje Mimarisi (Docker Compose)
Proje, `docker-compose.yml` kullanılarak şu servislerle ayağa kalkar:
1. **visionguard_app (Streamlit)**: Kullanıcı arayüzü (`app.py`).
2. **worker (İşçi)**: RabbitMQ üzerinden gelen tespit mesajlarını işleyip veritabanına kaydeder (`worker.py`).
3. **mcp_server**: Yapay Zeka Ajanlarının kullandığı API ve LLM köprüsü (`mcp_server.py`).
4. **agents**: Sistemi otonom olarak yöneten alt yapay zeka ajanları (`run_agents.py`).
5. **Altyapı Servisleri**: `postgres` (Veritabanı), `rabbitmq` (Mesaj Kuyruğu), `redis` (Anlık Bellek), `prometheus` ve `grafana` (Sistem İzleme).

---

## ⚙️ Kurulum ve Çalıştırma

### 1. YOLO Modelini Eklemek (ÖNEMLİ)
Görüntü işleme için kullanılan **YOLO modeli (.pt dosyası)** yüksek dosya boyutu nedeniyle GitHub'a yüklenmemiştir (veya `.gitignore` içerisindedir). Sistemi çalıştırmadan önce modeli manuel olarak eklemelisiniz:
1. Ana dizinde `model` adında bir klasör oluşturun (eğer yoksa).
2. Kullanmak istediğiniz YOLO ağırlık dosyasını (örneğin `yolo26n.pt`, `yolov8n.pt` vb.) bu klasörün içine kopyalayın.
*(Kodun varsayılan olarak `model/yolo26n.pt` dosyasını aradığını unutmayın).*

### 2. Ortam Değişkenleri (`.env` Dosyası)
Sistemi çalıştırmadan önce, proje ana dizininde bir `.env` dosyası bulunmalıdır. Bu dosya, sistemin kullanacağı yapay zeka modelini, API anahtarlarını ve Telegram ayarlarını içerir.

**Örnek `.env` Dosyası İçeriği:**
```env
# Hangi yapay zekayı kullanmak istiyorsun? (gemini veya ollama)
LLM_PROVIDER=ollama

# --- GEMINI AYARLARI ---
# Virgülle ayrılmış olarak birden fazla API Key girebilirsiniz.
GEMINI_KEYS=AIzaSyBv4IfQI_K...
GEMINI_MODEL=gemini-2.5-flash

# --- OLLAMA AYARLARI (Lokal Yapay Zeka) ---
# Bilgisayarınıza kurulu olan Ollama modelinin adı (Örn: gemma3:4b, llama3, mistral)
OLLAMA_MODEL=gemma3:4b
# Not: Docker içinden Windows'taki Ollama'ya erişmek için docker-compose dosyasında bu adres 
# http://host.docker.internal:11434 olarak otomatik ezilmektedir (ezilmesi doğrudur).
OLLAMA_URL=http://localhost:11434

# --- TELEGRAM BOT AYARLARI ---
TELEGRAM_BOT_TOKEN=8341616391:AAERPv...
TELEGRAM_CHAT_ID=1181992243
```

> ⚠️ **ÖNEMLİ BİLGİ:** Uygulamanın veritabanı (PostgreSQL) ve RabbitMQ/Redis gibi bağlantı şifreleri `.env` üzerinden değil, güvenlik ve pratiklik açısından doğrudan `docker-compose.yml` içindeki `environment` tanımlarından yönetilmektedir. Oraya müdahale etmenize gerek yoktur.

### 2. Docker ile Başlatma

Terminalinizi (komut satırı) projenin ana dizininde açın ve aşağıdaki komutu çalıştırın:

```bash
docker-compose up --build -d
```
* `-d` parametresi, konteynerlerin arka planda (detached) çalışmasını sağlar, terminalinizi meşgul etmez. Logları görmek için `docker-compose logs -f` komutunu kullanabilirsiniz.

### 3. Uygulamaya Erişim Portları
Sistem ayağa kalktıktan sonra tarayıcınızdan aşağıdaki adreslere gidebilirsiniz:
* **Ana Arayüz (Streamlit)**: `http://localhost:8501`
* **Sistem Metrikleri (Grafana)**: `http://localhost:3000` (Kullanıcı Adı: `admin` | Şifre: `admin`)
* **RabbitMQ Paneli**: `http://localhost:15672` (Kullanıcı Adı: `admin` | Şifre: `password123`)

---

## 📷 PC Web Kamerası Kullanımı Hakkında Uyarı
Docker konteynerleri (Linux VM), Windows bilgisayarınızın donanımlarına (örneğin USB PC Kameranıza) güvenlik gereği doğrudan erişemez. Bu nedenle Docker içindeki Streamlit arayüzünden `PC Kamera` başlatılamaz.
Görüntü analizini başarıyla kullanmak için:
* **Yöntem 1:** Arayüz üzerinden **Video Yükle** veya **IP Kamera** (RTSP/Network adresi olan kamera) seçeneklerini kullanın.
* **Yöntem 2 (İleri Seviye):** PC Kameranızı zorunlu olarak canlı kullanacaksanız; Docker'da sadece veritabanı ve RabbitMQ/Redis servislerini çalıştırıp, Streamlit arayüzünü (`app.py`) lokal Python ortamınızda (Windows üzerinden) manuel olarak başlatmalısınız.

---
*Geliştirme, sorular veya yeni özellik talepleri için ilgili klasörleri (detection, agents, mcp) inceleyebilirsiniz.*
