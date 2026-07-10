import os
import itertools
import requests
import base64
from dotenv import load_dotenv

# Yeni Google GenAI kütüphanesi
try:
    from google import genai
    from google.genai import types

    GOOGLE_AVAILABLE = True
except ImportError:
    GOOGLE_AVAILABLE = False

load_dotenv()


class LLMManager:
    def __init__(self):
        self.provider = os.getenv("LLM_PROVIDER", "ollama").lower()
        print(f"🚀 LLM Modu Aktif: {self.provider.upper()}")

        if self.provider == "gemini":
            self._setup_gemini()
        elif self.provider == "ollama":
            self._setup_ollama()
        else:
            raise ValueError("Geçersiz LLM_PROVIDER! .env dosyasını kontrol et.")

    def _setup_gemini(self):
        if not GOOGLE_AVAILABLE:
            raise ImportError("Gemini kullanmak için 'pip install google-genai' yapmalısın.")

        keys = os.getenv("GEMINI_KEYS", "").split(",")
        if not keys or keys == ['']:
            raise ValueError("GEMINI_KEYS tanımlanmamış!")

        self.key_cycle = itertools.cycle(keys)
        self.current_key = next(self.key_cycle)

        # Yeni kütüphanede bağlantı Client üzerinden yapılıyor
        self.client = genai.Client(api_key=self.current_key)
        self.model_name = 'gemini-2.5-flash'  # Model güncellendi!

    def _setup_ollama(self):
        self.url = os.getenv("OLLAMA_URL", "http://localhost:11434")
        self.model = os.getenv("OLLAMA_MODEL", "llama3.2-vision")

    def switch_key(self):
        self.current_key = next(self.key_cycle)
        self.client = genai.Client(api_key=self.current_key)
        print(f"🔄 [Gemini] Limit doldu. Yeni anahtara geçildi: {self.current_key[:5]}...")

    def generate(self, prompt, image_base64=None):
        if self.provider == "gemini":
            return self._call_gemini(prompt, image_base64)
        return self._call_ollama(prompt, image_base64)

    def _call_gemini(self, prompt, image_base64):
        try:
            contents = [prompt]

            # Görüntü varsa yeni kütüphane formatına göre ekle
            if image_base64:
                image_bytes = base64.b64decode(image_base64)
                image_part = types.Part.from_bytes(
                    data=image_bytes,
                    mime_type='image/jpeg'
                )
                contents.append(image_part)

            response = self.client.models.generate_content(
                model=self.model_name,
                contents=contents
            )
            return response.text

        except Exception as e:
            # 429 Too Many Requests (Limit) hatası alırsak diğer anahtara geç
            if "429" in str(e) or "quota" in str(e).lower() or "exhausted" in str(e).lower():
                self.switch_key()
                return self.generate(prompt, image_base64)
            return f"Gemini Hatası: {e}"

    def _call_ollama(self, prompt, image_base64):
        payload = {"model": self.model, "prompt": prompt, "stream": False}
        if image_base64:
            payload["images"] = [image_base64]

        try:
            response = requests.post(f"{self.url}/api/generate", json=payload)
            return response.json().get("response", "Yanıt alınamadı.")
        except Exception as e:
            return f"Ollama Hatası: {e}"