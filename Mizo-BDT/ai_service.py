# ai_service.py

from fastapi import FastAPI
from pydantic import BaseModel
from typing import List, Optional
import joblib
import numpy as np
import requests

# -------------------
# Model yükleme
# -------------------

RISK_MODEL_PATH = "risk_model.pkl"
FOLLOWUP_MODEL_PATH = "followup_model.pkl"

risk_model = joblib.load(RISK_MODEL_PATH)
followup_model = joblib.load(FOLLOWUP_MODEL_PATH)

app = FastAPI(
    title="Misophonia AI Service",
    description="Mizofoni destek uygulaması için risk skoru, öneri ve AI koç servisi.",
    version="1.0.0"
)

# -------------------
# Şema tanımları
# -------------------

class RiskInput(BaseModel):
    user_id: Optional[str] = None
    trigger_type: str
    context: str
    intensity: int
    primary_emotion: str
    avoidance_level: int
    cbt_stage: str
    coping_strategy: str = "none"
    secondary_emotion: Optional[str] = "none"
    phys_response: Optional[str] = "none"
    behavior_reaction: Optional[str] = "none"
    app_feature_used: Optional[str] = "none"
    gender: Optional[str] = "N"
    age: Optional[int] = 25
    anticipation_level: Optional[int] = 0

class RiskOutput(BaseModel):
    ai_risk_score: float
    followup_needed: int
    suggestions: List[str]

class ChatRequest(BaseModel):
    message: str
    language: Optional[str] = "tr"  # "tr" veya "en"
    cbt_stage: Optional[str] = None
    intensity: Optional[int] = None

class ChatResponse(BaseModel):
    reply: str

# -------------------
# Yardımcı fonksiyonlar
# -------------------

def clip01(x: float) -> float:
    return max(0.0, min(1.0, x))

def build_suggestions(risk: float, followup: int, data: RiskInput) -> List[str]:
    s = []

    # Risk seviyesine göre öneriler
    if risk >= 0.8:
        s.append("Şu an zorlanma düzeyin oldukça yüksek görünüyor.")
        s.append("Mümkünse ortamdan kısa süreli uzaklaş ve kulaklık/beyaz gürültü kullan.")
        s.append("Uygulamadaki nefes egzersizini hemen başlatmanı öneriyorum.")
    elif risk >= 0.5:
        s.append("Belirgin bir rahatsızlık var ama yönetilebilir düzeyde.")
        s.append("Dikkatini başka bir noktaya taşı (ekrandaki bir görev, sayma, nesne tarama).")
        s.append("Düşünceyi yeniden çerçevelerken kendine ‘Bu ses zararlı değil, sadece rahatsız edici.’ diyebilirsin.")
    else:
        s.append("Tetikleyiciyi fark etmiş olman çok değerli.")
        s.append("Kaçınmak yerine kısa süreli tolere etmeyi dene ve hislerini not et.")
    
    # CBT aşamasına göre ek
    if data.cbt_stage in ["exposure_low", "exposure_mid", "exposure_high"]:
        s.append("Şu an maruziyet çalışması sürecindesin; hissettiğin yoğunluğu 0-10 arası puanlayıp kaydet.")
    
    # Takip önerisi
    if followup == 1:
        s.append("Bu örüntü tekrar ediyorsa bir ruh sağlığı uzmanı ile görüşmen faydalı olabilir. Uygulama tıbbi tanı koymaz.")
    
    return s

def prepare_model_input(data: RiskInput):
    # Pipeline doğrudan DataFrame bekliyor; tek satırlık bir dict listesi oluşturuyoruz.
    row = {
        "trigger_type": data.trigger_type,
        "context": data.context,
        "primary_emotion": data.primary_emotion,
        "secondary_emotion": data.secondary_emotion,
        "phys_response": data.phys_response,
        "behavior_reaction": data.behavior_reaction,
        "cbt_stage": data.cbt_stage,
        "coping_strategy": data.coping_strategy,
        "app_feature_used": data.app_feature_used,
        "gender": data.gender,
        "age": data.age,
        "anticipation_level": data.anticipation_level,
        "intensity": data.intensity,
        "avoidance_level": data.avoidance_level,
    }

    import pandas as pd
    return pd.DataFrame([row])

def call_local_llm(prompt: str) -> str:
    """
    Yerel Ollama + LLaMA3.1:8b ile konuşur.
    Ollama varsayılan endpoint: http://localhost:11434
    """
    try:
        resp = requests.post(
            "http://localhost:11434/api/chat",
            json={
                "model": "llama3.1:8b",
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "Sen mizofoni yaşayan kullanıcılar için destekleyici bir dijital asistanısın. "
                            "Bilişsel Davranışçı Terapi (CBT) ilkelerine UYGUN konuşursun. "
                            "Tanı koymazsın, ilaç önermezsin, kullanıcıyı yargılamazsın. "
                            "Kısa, somut, uygulanabilir öneriler verirsin. "
                            "Kendi kendine zarar, intihar veya ağır kriz belirtileri görürsen, "
                            "acil profesyonel destek ve kriz hatlarına yönlendirirsin. "
                            "Üslubun sakin, empatik ve net olsun."
                        )
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "stream": False
            },
            timeout=20
        )
        resp.raise_for_status()
        data = resp.json()
        # Ollama chat formatında yanıt:
        if "message" in data and "content" in data["message"]:
            return data["message"]["content"].strip()
        # Bazı sürümlerde farklı yapı olabilir
        if "choices" in data and data["choices"]:
            return data["choices"][0]["message"]["content"].strip()
        return "Şu anda yanıt üretemedim, lütfen tekrar dener misin?"
    except Exception:
        return (
            "Yerel yapay zeka servisine şu anda erişemiyorum. "
            "Teknik bir sorun olabilir; daha sonra tekrar deneyebilirsin."
        )

# -------------------
# Endpointler
# -------------------

@app.post("/predict_risk", response_model=RiskOutput)
def predict_risk(data: RiskInput):
    X = prepare_model_input(data)

    # risk_model direkt pipeline olduğu için ekstra preprocessor çağırmaya gerek yok
    risk = float(risk_model.predict(X)[0])
    risk = float(f"{clip01(risk):.2f}")

    followup_proba = followup_model.predict_proba(X)[0][1]
    followup_flag = 1 if followup_proba >= 0.5 else 0

    suggestions = build_suggestions(risk, followup_flag, data)

    return RiskOutput(
        ai_risk_score=risk,
        followup_needed=followup_flag,
        suggestions=suggestions
    )

@app.post("/ai/chat", response_model=ChatResponse)
def ai_chat(req: ChatRequest):
    # Kullanıcının mesajını CBT bağlamına yerleştirelim
    prefix_tr = (
        "Kullanıcı mizofoni ile ilişkili bir tetikleyici veya duygu paylaşıyor. "
        "Kısa, anlaşılır, empatik ve uygulanabilir öneriler ver. "
        "Tanı koyma, 'kesinlikle' gibi iddialı ifadelerden kaçın. "
        "Gerekirse profesyonel destek öner ama baskıcı olma.\n\n"
    )

    if req.language == "tr":
        final_prompt = prefix_tr + f"Kullanıcı mesajı: {req.message}"
    else:
        final_prompt = (
            "The user is struggling with misophonia-related triggers. "
            "Respond in a brief, clear, compassionate way, aligned with CBT principles. "
            "Do not diagnose. Suggest simple coping strategies. "
            "If there are signs of crisis, gently suggest professional help.\n\n"
            f"User message: {req.message}"
        )

    reply = call_local_llm(final_prompt)
    return ChatResponse(reply=reply)
