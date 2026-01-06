from fastapi import FastAPI
from pydantic import BaseModel
from typing import Optional
import requests
import logging

# Basit log ayarı
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("mizo-chat")

app = FastAPI(
    title="Misophonia Chatbot Service",
    description="Mizofoni odaklı CBT-uyumlu AI koç (llama3.1:8b - Ollama).",
    version="1.0.1"
)

class ChatRequest(BaseModel):
    message: str
    language: Optional[str] = "tr"   # "tr" veya "en"
    cbt_stage: Optional[str] = None
    intensity: Optional[int] = None

class ChatResponse(BaseModel):
    reply: str

def call_local_llm(prompt: str) -> str:
    """
    Ollama (http://localhost:11434) üzerinden llama3.1:8b modelini kullanır.
    """
    url = "http://localhost:11434/api/chat"

    payload = {
    "model": "llama3.1:8b",  
    "messages": [
        {
            "role": "system",
            "content": (
                "Sen mizofoni yaşayan kullanıcılar için tasarlanmış dijital bir destek asistanısın. "
                "Bilişsel Davranışçı Terapi (CBT) ilkelerine uygun, kısa ve somut öneriler ver. "
                "Tanı koymazsın, ilaç önermezsin, kriz hattı yerine geçmezsin. "
                "Cevapların 2-4 cümleyi geçmesin."
            )
        },
        {
            "role": "user",
            "content": prompt
        }
    ],
    "stream": False,
    "options": {
        "num_predict": 120,      # maksimum token; gereksiz roman yazmasın
        "temperature": 0.6,      # stabil, çok saçmalamadan
    },
    "keep_alive": "5m"          # model RAM'de kalsın, her seferinde yeniden yüklemesin
}

    try:
        # İlk yükleme uzun sürebileceği için timeout'u yükselttik.
        resp = requests.post(url, json=payload, timeout=300)

        if resp.status_code != 200:
            # Ollama bir hata döndürüyorsa direkt gösterelim ki debug edebilesin.
            return f"Ollama hata kodu: {resp.status_code}, detay: {resp.text}"

        data = resp.json()

        # Standart Ollama /api/chat formatı:
        # { "message": { "role": "...", "content": "..." }, "done": true, ... }
        if isinstance(data, dict):
            if "message" in data and isinstance(data["message"], dict):
                content = data["message"].get("content")
                if content:
                    return content.strip()

            # Bazı eski/alternatif formatlar
            if "choices" in data and data["choices"]:
                msg = data["choices"][0].get("message", {})
                content = msg.get("content")
                if content:
                    return content.strip()

        # Beklenmeyen format:
        return f"Ollama beklenmeyen formatta cevap verdi: {str(data)[:300]}"

    except requests.exceptions.Timeout:
        return (
            "Modelden yanıt alınırken süre sınırı aşıldı. "
            "Lütfen yeniden dene; ilk çalıştırmada model yüklenmesi daha uzun sürebilir."
        )
    except Exception as e:
        # Burada gerçek hatayı göstermek debug için işine yarar:
        return f"Yerel yapay zekâ servisi hatası: {repr(e)}"

@app.post("/ai/chat", response_model=ChatResponse)
def ai_chat(req: ChatRequest):
    if req.language == "tr":
        prefix = (
            "Kullanıcı mizofoni ile ilişkili bir tetikleyici veya duygu paylaşıyor. "
            "Türkçe, sade, empatik ve uygulanabilir öneriler ver. "
            "Tanı koyma, tıbbi sözler kullanma, kesin çözüm vaat etme. "
            "1-3 maddelik net öneriler sun.\n\n"
        )
    else:
        prefix = (
            "The user is experiencing misophonia-related triggers or distress. "
            "Respond briefly and compassionately, aligned with CBT principles. "
            "Offer 1-3 clear coping strategies. Do not diagnose.\n\n"
        )

    extra = ""
    if req.cbt_stage:
        extra += f"Kullanıcının çalışma aşaması: {req.cbt_stage}. "
    if req.intensity is not None:
        extra += f"Bildirdiği yoğunluk: {req.intensity}/10. "

    final_prompt = f"{prefix}{extra}Kullanıcı mesajı: {req.message}"
    reply = call_local_llm(final_prompt)

    return ChatResponse(reply=reply)
