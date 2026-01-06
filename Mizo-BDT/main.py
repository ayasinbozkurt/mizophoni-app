# main.py
#FastAPI sunucu (kaydetme + export).
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import os, json, csv, datetime
from fastapi import Body
from ai import analyze_with_llm

# --- Ayarlar: hedef klasör (masaüstü) ---
DESKTOP = os.path.join(os.path.expanduser("~"), "Desktop")
EXPORT_DIR = os.path.join(DESKTOP, "MizofoniExports")
os.makedirs(EXPORT_DIR, exist_ok=True)

JSON_FILE = os.path.join(EXPORT_DIR, "entries.json")
CSV_FILE = os.path.join(EXPORT_DIR, "entries.csv")

# --- FastAPI app ---
app = FastAPI(title="Mizofoni Saver API")

# Allow local web page to call this server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8000", "http://127.0.0.1:8000", "null", "*"],  # dev convenience
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Pydantic model for incoming entry ---
class Entry(BaseModel):
    id: Optional[str]
    ts: Optional[str]
    trigger: Optional[str]
    distressPre: Optional[int]
    distressPost: Optional[int]
    helpfulness: Optional[int]
    suggestion: Optional[str]
    autoThought: Optional[str]
    behavior: Optional[str]

# Helper: ensure json file exists
def ensure_json():
    if not os.path.exists(JSON_FILE):
        with open(JSON_FILE, "w", encoding="utf-8") as f:
            json.dump([], f, ensure_ascii=False, indent=2)

# Helper: append to json
def append_json(obj: dict):
    ensure_json()
    with open(JSON_FILE, "r+", encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError:
            data = []
        data.append(obj)
        f.seek(0)
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.truncate()

# Helper: append to csv (with header)
def append_csv(obj: dict):
    header = ["id","ts","trigger","distressPre","distressPost","helpfulness","autoThought","behavior","suggestion"]
    write_header = not os.path.exists(CSV_FILE)
    with open(CSV_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if write_header:
            writer.writerow(header)
        row = [
            obj.get("id",""),
            obj.get("ts",""),
            obj.get("trigger",""),
            obj.get("distressPre",""),
            obj.get("distressPost",""),
            obj.get("helpfulness",""),
            obj.get("autoThought",""),
            obj.get("behavior",""),
            obj.get("suggestion","")
        ]
        writer.writerow(row)

@app.post("/api/entry")
async def receive_entry(entry: Entry, request: Request):
    # fill missing fields
    obj = entry.dict()
    if not obj.get("ts"):
        obj["ts"] = datetime.datetime.utcnow().isoformat()
    if not obj.get("id"):
        obj["id"] = str(int(datetime.datetime.utcnow().timestamp() * 1000))
    try:
        append_json(obj)
        append_csv(obj)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Kaydetme hatası: {e}")
    return {"status":"ok", "saved_to": EXPORT_DIR}

@app.get("/api/export")
async def manual_export():
    # returns paths (server-side) — files are on Desktop
    return {"json": JSON_FILE, "csv": CSV_FILE}

@app.get("/")
async def root():
    return {"msg":"Mizofoni Saver API. POST /api/entry with JSON to save."}

@app.post("/api/analyze")
async def analyze(payload: dict = Body(...)):
    note = payload.get("note","") or ""
    trigger = payload.get("trigger","Diğer") or "Diğer"
    distress = int(payload.get("distressPre", 5))
    result = analyze_with_llm(note, trigger, distress)
    # Güvenlik: KRIZ ise yönlendirme bayrağı
    if result.get("risk") == "KRIZ":
        result["suggestion"] = "Kriz algılandı. Lütfen bulunduğun ülkedeki acil yardım hattına başvur."
    return result