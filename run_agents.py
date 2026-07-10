import subprocess
import time
import sys
import os


ortam_degiskenleri = os.environ.copy()
ortam_degiskenleri["PYTHONPATH"] = os.getcwd()

# Çalıştırılacak ajanların listesi
ajanlar = [
    "agent_db.py",
    "agent_night.py",
    "agent_vip.py",
    "agent_counter.py",
    "agent_image.py",
    "agent_llm.py",
    "agent_telegram.py",
    "agent_video.py"
]

islemler = []

print("🚀 Orkestratör başlatılıyor... Ajanlar uyandırılıyor.\n" + "-" * 50)

try:
    for ajan in ajanlar:
        p = subprocess.Popen([sys.executable, f"agent/{ajan}"],env=ortam_degiskenleri)
        islemler.append(p)
        print(f"✅ {ajan} sahaya sürüldü.")
        time.sleep(1)

    print("-" * 50)
    print("🎯 BÜTÜN AJANLAR AKTİF! Hepsini aynı anda kapatmak için CTRL+C yapın.\n")

    # Yönetici scriptin kapanmaması için ajanları bekle
    for p in islemler:
        p.wait()

except KeyboardInterrupt:
    print("\n\n🛑 Kapatılma komutu alındı! Bütün ajanlar görevden çekiliyor...")
    for p in islemler:
        p.terminate()
    print("👋 Sistem güvenle kapatıldı.")