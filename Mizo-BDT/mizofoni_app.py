import os
import json
import datetime
import statistics
import shutil
import threading

import customtkinter as ctk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from tkinter import filedialog as fd

from pymongo import MongoClient
from PIL import Image
import requests

# ================== GENEL AYARLAR ==================
BASE_EXPORT_DIR = os.path.join(os.path.expanduser("~"), "Desktop", "MizofoniExports")
os.makedirs(BASE_EXPORT_DIR, exist_ok=True)

# MongoDB
MONGO_URI = "mongodb://localhost:27017"
MONGO_DB_NAME = "mizofoni_app"
MONGO_USERS_COLLECTION = "users"

mongo_client = MongoClient(MONGO_URI)
mongo_db = mongo_client[MONGO_DB_NAME]
users_col = mongo_db[MONGO_USERS_COLLECTION]

# AI Servis (LLM Chatbot)
AI_CHAT_API_URL = "http://localhost:8000/ai/chat"  # FastAPI LLM servisin buraya bağlı

# Global durum
current_user = None
USER_DIR = None
JSON_PATH = None
SOUNDS_DIR = None
data = []
main_tabs = None  # logout için referans

# Arka plan resmi (giriş ekranı)
REL_BG_NAME = "ai.jpg"
ABS_BG_PATH = r"C:\Users\Ahmet Yasin\Desktop\TEZ\ai.jpg"

# ================== UYGULAMA & TEMA ==================
ctk.set_appearance_mode("light")

PRIMARY_BG = "#E4F0FF"      # login / ana
SURFACE_BG = "#FFFFFF"
PRIMARY_COLOR = "#4B84D9"   # login mavi
REGISTER_COLOR = "#EF4444"  # kayıt modu kırmızı

app = ctk.CTk()
app.title("Mizofoni Destek Uygulaması")
app.geometry("980x720")


# ================== KULLANICI YÖNETİMİ (MongoDB) ==================
def save_user(username: str, password: str, hint: str, name: str, surname: str, age_str: str):
    username = username.strip()
    name = name.strip()
    surname = surname.strip()
    hint = hint.strip()

    if not username or not password:
        return False, "Kullanıcı adı ve şifre zorunlu."
    if not name or not surname:
        return False, "Lütfen ad ve soyadını gir."

    age = None    # yaş isteğe bağlı
    if age_str:
        try:
            age = int(age_str)
            if age <= 0:
                return False, "Yaş 0'dan büyük olmalı."
        except ValueError:
            return False, "Yaş sadece sayı olmalı."

    if users_col.find_one({"username": username}):
        return False, "Bu kullanıcı adı zaten kayıtlı."

    doc = {
        "username": username,
        "password": password,  # Not: prod ortamında hash kullanılmalı
        "hint": hint,
        "name": name,
        "surname": surname,
    }
    if age is not None:
        doc["age"] = age

    users_col.insert_one(doc)
    return True, "Kayıt başarılı. Şifreni güvenli bir yerde saklamayı unutma."


def validate_user(username: str, password: str):
    if not username or not password:
        return "no_user", "Kullanıcı adı ve şifre gerekli.", None

    user = users_col.find_one({"username": username})
    if not user:
        return "no_user", "Bu kullanıcı adına ait hesap bulunamadı.", None

    if user.get("password") != password:
        hint = user.get("hint", "")
        if hint:
            return "wrong_pass", f"Şifre hatalı. Şifre ipucun: {hint}", user
        else:
            return "wrong_pass", "Şifre hatalı.", user

    return "ok", "Giriş başarılı.", user


def init_user_files(username: str):
    global current_user, USER_DIR, JSON_PATH, SOUNDS_DIR
    current_user = username
    USER_DIR = os.path.join(BASE_EXPORT_DIR, username)
    os.makedirs(USER_DIR, exist_ok=True)

    JSON_PATH = os.path.join(USER_DIR, "entries.json")
    SOUNDS_DIR = os.path.join(USER_DIR, "sounds")
    os.makedirs(SOUNDS_DIR, exist_ok=True)


def update_username_in_db(old_username: str, password: str, new_username: str):
    new_username = new_username.strip()
    if not new_username:
        return False, "Yeni kullanıcı adı boş olamaz."
    if users_col.find_one({"username": new_username}):
        return False, "Bu kullanıcı adı zaten kullanılıyor."

    user = users_col.find_one({"username": old_username})
    if not user or user.get("password") != password:
        return False, "Mevcut şifre hatalı."

    users_col.update_one(
        {"_id": user["_id"]},
        {"$set": {"username": new_username}}
    )

    old_dir = os.path.join(BASE_EXPORT_DIR, old_username)
    new_dir = os.path.join(BASE_EXPORT_DIR, new_username)
    try:
        if os.path.exists(old_dir):
            os.rename(old_dir, new_dir)
    except Exception:
        pass

    return True, "Kullanıcı adı güncellendi."


def update_password_in_db(username: str, old_password: str, new_password: str):
    if not new_password:
        return False, "Yeni şifre boş olamaz."
    user = users_col.find_one({"username": username})
    if not user or user.get("password") != old_password:
        return False, "Mevcut şifre hatalı."
    users_col.update_one(
        {"_id": user["_id"]},
        {"$set": {"password": new_password}}
    )
    return True, "Şifre güncellendi."


# ================== DUYGU / ÖNERİ ==================
def tahmin_duygu(note: str) -> str:
    text = note.lower()
    if any(w in text for w in ["öfke", "sinir", "rahatsız", "gerdi", "tahammül", "dayanamıyorum"]):
        return "Olumsuz (Öfke / Rahatsızlık)"
    elif any(w in text for w in ["kork", "kaygı", "endişe", "panik"]):
        return "Kaygı"
    elif any(w in text for w in ["rahat", "iyi", "sakin", "daha iyi"]):
        return "Olumlu (Rahatlama)"
    else:
        return "Nötr"


def öneri_uret(trigger: str, emotion: str) -> str:
    trigger = trigger or "Belirtilmemiş"
    if trigger == "Çiğneme":
        if "Öfke" in emotion or "Rahatsızlık" in emotion:
            return (
                "Bu tepki birçok mizofoni yaşayan kişi için tanıdık. "
                "4-4-6 nefes denemeyi, bakışlarını başka bir noktaya çevirmeyi ve "
                "'Bu ses bana ağır geliyor ama güvende olmama engel değil.' cümlesini tekrarlamayı deneyebilirsin."
            )
        else:
            return (
                "Kısa bir nefes egzersizi yapabilir, mümkünse ortamdan birkaç dakikalığına uzaklaşabilirsin. "
                "Bu bir zayıflık değil; sinir sisteminin hassasiyeti."
            )
    elif trigger == "Tıklatma":
        return (
            "Tıklama sesine odaklanmak yerine odadaki başka nötr bir sese veya objeye dikkati yönlendirmeyi deneyebilirsin. "
            "Arka plan sesi veya kulaklık da yardımcı olabilir."
        )
    elif trigger == "Nefes":
        return (
            "Yakın nefes sesleri zorlayıcı olabilir. Kendi nefesine odaklanmak, omuzlarını gevşetmek ve "
            "gözlerini kısa süre kapatmak rahatlatabilir."
        )
    else:
        return (
            "Yaşadığın tepki gerçek ve anlaşılır. Yavaş nefes al-ver, mümkün olduğunda küçük bir ortam değişikliği yap "
            "ve kendini suçlamamaya çalış."
        )


# ================== KAYIT / GRAFİK / LİSTE ==================
def get_selected_trigger():
    base = tetik_combo.get()
    if base == "Diğer":
        custom = tetik_diger_entry.get().strip()
        return custom if custom else "Diğer"
    return base


def kaydet_kayit():
    global data
    note_text = not_textbox.get("0.0", "end").strip()
    trigger_val = get_selected_trigger()

    try:
        # CTkSegmentedButton.get() -> string (örn. "5")
        pre_val = int(str(distress_pre_slider.get()))
        post_val = int(str(distress_post_slider.get()))
    except Exception:
        durum_label.configure(text="Lütfen rahatsızlık düzeyi değerlerini kontrol et.")
        return

    emotion = tahmin_duygu(note_text)
    öneri = öneri_uret(trigger_val, emotion)

    entry = {
        "ts": datetime.datetime.now().isoformat(timespec="seconds"),
        "trigger": trigger_val,
        "distress_pre": pre_val,
        "distress_post": post_val,
        "note": note_text,
        "emotion": emotion,
        "suggestion": öneri,
    }

    data.append(entry)

    if JSON_PATH:
        with open(JSON_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    durum_label.configure(text=f"✅ Kayıt eklendi (Toplam: {len(data)}).")
    öneri_label.configure(
        text=f"🧠 Tahmin edilen duygu: {emotion}\n💬 Öneri: {öneri}"
    )
    not_textbox.delete("0.0", "end")

    ciz_grafik()
    istatistik_guncelle()
    tetik_listesini_guncelle()


def ciz_grafik():
    for widget in grafik_frame.winfo_children():
        widget.destroy()

    fig, ax = plt.subplots(figsize=(4.8, 2.2))

    if not data:
        ax.text(0.5, 0.5, "Henüz kayıt yok", ha="center", va="center")
        ax.axis("off")
    else:
        farklar = [d["distress_pre"] - d["distress_post"] for d in data]
        ax.bar(range(1, len(farklar) + 1), farklar)
        ax.set_title("Rahatsızlık Düzeyi Farkları (önce - sonra)")
        ax.set_xlabel("Kayıt #")
        ax.set_ylabel("Δ Distress")
        ax.grid(True, linestyle="--", alpha=0.3)

    canvas = FigureCanvasTkAgg(fig, master=grafik_frame)
    canvas.draw()
    canvas.get_tk_widget().pack(fill="both", expand=True)


def istatistik_guncelle():
    if not data:
        istat_label.configure(text="Henüz kayıt yok.")
        return
    farklar = [d["distress_pre"] - d["distress_post"] for d in data]
    ort = round(statistics.mean(farklar), 2)
    istat_label.configure(
        text=f"Toplam kayıt: {len(data)}  |  Ortalama iyileşme: {ort}"
    )


def tetik_listesini_guncelle():
    for w in tetik_list_frame.winfo_children():
        w.destroy()

    if not data:
        ctk.CTkLabel(tetik_list_frame, text="Henüz kayıt yok.").pack(anchor="w", pady=4)
        return

    for d in reversed(data):
        ts = d.get("ts", "-")
        trig = d.get("trigger", "-")
        pre_ = d.get("distress_pre", "-")
        post_ = d.get("distress_post", "-")
        emo = d.get("emotion", "-")

        text = f"[{ts}] {trig} | Önce: {pre_}  Sonra: {post_}  | Duygu: {emo}"
        lbl = ctk.CTkLabel(
            tetik_list_frame,
            text=text,
            anchor="w",
            justify="left",
        )
        lbl.pack(fill="x", pady=2)


def verileri_yukle():
    global data
    data = []
    if JSON_PATH and os.path.exists(JSON_PATH):
        try:
            with open(JSON_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            data = []
    ciz_grafik()
    istatistik_guncelle()
    tetik_listesini_guncelle()
    guncelle_ses_listesi()


# ================== SES MODÜLÜ ==================
def upload_sound():
    if not SOUNDS_DIR:
        return
    filepath = fd.askopenfilename(
        title="Ses dosyası seç",
        filetypes=(
            ("Ses Dosyaları", "*.wav *.mp3 *.ogg *.flac"),
            ("Tüm Dosyalar", "*.*"),
        ),
    )
    if not filepath:
        return
    try:
        filename = os.path.basename(filepath)
        target_path = os.path.join(SOUNDS_DIR, filename)
        shutil.copy2(filepath, target_path)
        guncelle_ses_listesi()
    except Exception as e:
        ctk.CTkLabel(sound_list_frame, text=f"Hata: {e}").pack(anchor="w")


def guncelle_ses_listesi():
    for w in sound_list_frame.winfo_children():
        w.destroy()
    if not SOUNDS_DIR or not os.path.isdir(SOUNDS_DIR):
        ctk.CTkLabel(sound_list_frame, text="Ses klasörü bulunamadı.").pack(anchor="w")
        return

    files = [f for f in os.listdir(SOUNDS_DIR) if os.path.isfile(os.path.join(SOUNDS_DIR, f))]
    if not files:
        ctk.CTkLabel(sound_list_frame, text="Henüz yüklenmiş ses yok.").pack(anchor="w")
        return

    ctk.CTkLabel(
        sound_list_frame,
        text="Yüklediğin sesler:",
        font=ctk.CTkFont(size=14, weight="bold")
    ).pack(anchor="w", pady=(0, 4))

    for f in files:
        ctk.CTkLabel(sound_list_frame, text=f"- {f}", anchor="w").pack(anchor="w")


# ================== LOGOUT ==================
def logout():
    global current_user, USER_DIR, JSON_PATH, SOUNDS_DIR, data, main_tabs
    data = []
    current_user = None
    USER_DIR = None
    JSON_PATH = None
    SOUNDS_DIR = None

    if main_tabs is not None:
        main_tabs.destroy()
        main_tabs = None

    build_login_ui()


# ================== GİRİŞ EKRANI ==================
def build_login_ui():
    for widget in app.winfo_children():
        widget.destroy()

    outer = ctk.CTkFrame(app, fg_color=PRIMARY_BG)
    outer.pack(fill="both", expand=True)

    global bg_ctk, bg_label
    bg_ctk = None
    bg_label = None

    pil_img = None
    try:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        rel_path = os.path.join(script_dir, REL_BG_NAME)
        if os.path.exists(rel_path):
            pil_img = Image.open(rel_path)
        elif os.path.exists(ABS_BG_PATH):
            pil_img = Image.open(ABS_BG_PATH)
    except Exception as e:
        print("Arka plan yüklenemedi:", e)
        pil_img = None

    if pil_img is not None:
        app.update_idletasks()
        init_w = app.winfo_width() or 980
        init_h = app.winfo_height() or 720

        bg_ctk = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(init_w, init_h))
        bg_label = ctk.CTkLabel(outer, image=bg_ctk, text="")
        bg_label.place(relx=0.5, rely=0.5, relwidth=1, relheight=1, anchor="center")
        bg_label.lower()

        outer.bg_image_pil = pil_img
        outer.bg_image_ctk = bg_ctk

        def resize_bg(event):
            if event.width > 0 and event.height > 0:
                outer.bg_image_ctk = ctk.CTkImage(
                    light_image=outer.bg_image_pil,
                    dark_image=outer.bg_image_pil,
                    size=(event.width, event.height),
                )
                bg_label.configure(image=outer.bg_image_ctk)

        outer.bind("<Configure>", resize_bg)
    else:
        outer.configure(fg_color=PRIMARY_BG)

    # NAVBAR
    navbar = ctk.CTkFrame(outer, fg_color="#0f172a", corner_radius=0)
    navbar.pack(fill="x", side="top")

    logo_label = ctk.CTkLabel(
        navbar,
        text="mizo",
        font=ctk.CTkFont(size=18, weight="bold"),
        text_color=PRIMARY_COLOR,
    )
    logo_label.pack(side="left", padx=(20, 4), pady=14)

    app_name_label = ctk.CTkLabel(
        navbar,
        text="Mizofoni Destek",
        font=ctk.CTkFont(size=15),
        text_color="#e5e7eb",
    )
    app_name_label.pack(side="left", pady=14)

    spacer = ctk.CTkLabel(navbar, text="")
    spacer.pack(side="left", expand=True)

    login_state = {"frame": None}

    def create_login_panel():
        if login_state["frame"] is not None:
            login_state["frame"].destroy()

        login_frame = ctk.CTkFrame(outer, fg_color=SURFACE_BG, corner_radius=20)
        login_frame.place(relx=0.5, rely=0.5, anchor="center")
        login_state["frame"] = login_frame

        mode = {"value": "login"}

        header = ctk.CTkLabel(
            login_frame,
            text="Giriş Yap",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=PRIMARY_COLOR,
        )
        header.pack(pady=(16, 2))

        sub = ctk.CTkLabel(
            login_frame,
            text="Hesabınla devam et veya kayıt ol.",
            font=ctk.CTkFont(size=12),
            text_color="#6B7280",
            wraplength=320,
        )
        sub.pack(pady=(0, 10))

        user_entry = ctk.CTkEntry(login_frame, placeholder_text="Kullanıcı adı")
        user_entry.pack(padx=18, pady=(4, 4), fill="x")

        pass_frame = ctk.CTkFrame(login_frame, fg_color="transparent")
        pass_frame.pack(padx=18, pady=(0, 6), fill="x")

        pass_entry = ctk.CTkEntry(pass_frame, placeholder_text="Şifre", show="*")
        pass_entry.pack(side="left", fill="x", expand=True)

        pass_visible = {"v": False}

        def toggle_pass():
            pass_visible["v"] = not pass_visible["v"]
            if pass_visible["v"]:
                pass_entry.configure(show="")
                eye_btn.configure(text="🙈")
            else:
                pass_entry.configure(show="*")
                eye_btn.configure(text="👁")

        eye_btn = ctk.CTkButton(
            pass_frame,
            text="👁",
            width=30,
            command=toggle_pass,
            fg_color="transparent",
            text_color="#6B7280",
            hover_color="#E5E7EB",
        )
        eye_btn.pack(side="left", padx=(6, 0))

        name_entry = ctk.CTkEntry(login_frame, placeholder_text="Ad")
        surname_entry = ctk.CTkEntry(login_frame, placeholder_text="Soyad")
        age_entry = ctk.CTkEntry(login_frame, placeholder_text="Yaş (sadece sayı)")
        hint_entry = ctk.CTkEntry(login_frame, placeholder_text="Şifre ipucu (isteğe bağlı)")

        hint_label = ctk.CTkLabel(
            login_frame,
            text="Şifreni unutursan bu ipucu sana hatırlatsın; başkası anlamasın.",
            font=ctk.CTkFont(size=10),
            text_color="#9CA3AF",
            wraplength=320,
            justify="left",
        )

        feedback_label = ctk.CTkLabel(login_frame, text="", text_color="#DC2626")
        feedback_label.pack(pady=(2, 4))

        mode_frame = ctk.CTkFrame(login_frame, fg_color="transparent")
        mode_frame.pack(pady=(0, 4))

        def do_login():
            username = user_entry.get().strip()
            password = pass_entry.get().strip()
            status, msg, user = validate_user(username, password)
            if status == "ok":
                init_user_files(username)
                build_main_ui()
            else:
                feedback_label.configure(text=msg, text_color="#DC2626")

        def do_register():
            username = user_entry.get().strip()
            password = pass_entry.get().strip()
            name = name_entry.get().strip()
            surname = surname_entry.get().strip()
            age = age_entry.get().strip()
            hint = hint_entry.get().strip()
            success, msg = save_user(username, password, hint, name, surname, age)
            feedback_label.configure(
                text=msg,
                text_color="#059669" if success else "#DC2626"
            )
            if success:
                set_mode_login()

        def set_mode_login():
            mode["value"] = "login"
            header.configure(text="Giriş Yap", text_color=PRIMARY_COLOR)
            sub.configure(
                text="Hesabınla devam et veya kayıt ol.",
                text_color="#6B7280",
            )
            for w in (name_entry, surname_entry, age_entry, hint_entry, hint_label):
                w.pack_forget()
            feedback_label.configure(text="", text_color="#DC2626")
            action_btn.configure(
                text="Giriş Yap",
                fg_color=PRIMARY_COLOR,
                command=do_login,
            )

        def set_mode_register():
            mode["value"] = "register"
            header.configure(text="Kayıt Ol", text_color=REGISTER_COLOR)
            sub.configure(
                text="Kısa bir form ile kendine özel alan oluştur.",
                text_color=REGISTER_COLOR,
            )
            name_entry.pack(padx=18, pady=(4, 2), fill="x")
            surname_entry.pack(padx=18, pady=(0, 2), fill="x")
            age_entry.pack(padx=18, pady=(0, 2), fill="x")
            hint_entry.pack(padx=18, pady=(0, 2), fill="x")
            hint_label.pack(padx=18, pady=(0, 4))
            feedback_label.configure(text="", text_color="#DC2626")
            action_btn.configure(
                text="Kaydı Tamamla",
                fg_color=REGISTER_COLOR,
                command=do_register,
            )

        login_btn = ctk.CTkButton(
            mode_frame,
            text="Giriş Modu",
            width=100,
            fg_color=PRIMARY_COLOR,
            command=set_mode_login,
        )
        register_btn = ctk.CTkButton(
            mode_frame,
            text="Kayıt Modu",
            width=100,
            fg_color="#F97316",
            command=set_mode_register,
        )
        login_btn.pack(side="left", padx=4)
        register_btn.pack(side="left", padx=4)

        action_btn = ctk.CTkButton(
            login_frame,
            text="Giriş Yap",
            fg_color=PRIMARY_COLOR,
            width=180,
            command=do_login,
        )
        action_btn.pack(pady=(6, 14))

        set_mode_login()

    def toggle_login_panel():
        if login_state["frame"] is None:
            create_login_panel()
        else:
            f = login_state["frame"]
            if str(f.winfo_viewable()) == "1":
                f.place_forget()
            else:
                f.place(relx=0.5, rely=0.5, anchor="center")

    nav_login_btn = ctk.CTkButton(
        navbar,
        text="Giriş Yap / Kayıt Ol",
        fg_color=PRIMARY_COLOR,
        hover_color="#2563EB",
        corner_radius=18,
        width=150,
        command=toggle_login_panel,
    )
    nav_login_btn.pack(side="right", padx=20, pady=10)

    # HERO SOL
    hero_frame = ctk.CTkFrame(outer, fg_color="#0f172a", corner_radius=22)
    hero_frame.place(relx=0.24, rely=0.55, anchor="center")

    hero_title = ctk.CTkLabel(
        hero_frame,
        text="Mizofoniyle başa çıkmana\nyardımcı olan güvenli alan.",
        font=ctk.CTkFont(size=22, weight="bold"),
        text_color="#BFDBFE",
        justify="left",
    )
    hero_title.pack(padx=20, pady=(16, 4), anchor="w")

    hero_sub = ctk.CTkLabel(
        hero_frame,
        text=(
            "Tetikleyici seslerini kaydet, duygusal tepkilerini izle ve "
            "bilimsel temelli stratejilerle kontrolü yavaş yavaş geri al."
        ),
        font=ctk.CTkFont(size=13),
        text_color="#E5E7EB",
        wraplength=320,
        justify="left",
    )
    hero_sub.pack(padx=20, pady=(0, 10), anchor="w")

    for txt in (
        "• Günlük kayıtlarla kendi tetikleyicini tanı.",
        "• Duygu takibi ile iyileşme sürecini görselleştir.",
        "• Kişiselleştirilmiş önerilerle baş etme stratejisi geliştir.",
    ):
        ctk.CTkLabel(
            hero_frame,
            text=txt,
            font=ctk.CTkFont(size=12),
            text_color="#9CA3AF",
            justify="left",
        ).pack(padx=20, anchor="w")

    start_btn = ctk.CTkButton(
        hero_frame,
        text="Hemen Başla",
        fg_color=PRIMARY_COLOR,
        hover_color="#2563EB",
        corner_radius=18,
        width=140,
        command=toggle_login_panel,
    )
    start_btn.pack(padx=20, pady=(14, 16), anchor="w")

    # HERO SAĞ KART
    right_card = ctk.CTkFrame(outer, fg_color="#F9FAFB", corner_radius=22)
    right_card.place(relx=0.73, rely=0.52, anchor="center")

    rc_title = ctk.CTkLabel(
        right_card,
        text="Duygu Takip Özeti",
        font=ctk.CTkFont(size=14, weight="bold"),
        text_color="#111827",
    )
    rc_title.pack(padx=18, pady=(12, 2), anchor="w")

    rc_sub = ctk.CTkLabel(
        right_card,
        text="Kayıtlarınla birlikte, tetikleyici seslere verdiğin\ntepkilerdeki değişimi zamanla gör.",
        font=ctk.CTkFont(size=11),
        text_color="#6B7280",
        justify="left",
    )
    rc_sub.pack(padx=18, pady=(0, 8), anchor="w")

    rc_stat1 = ctk.CTkLabel(
        right_card,
        text="✓ Düzenli kayıt tutan kullanıcılar: Daha kontrollü hissetme oranı ↑",
        font=ctk.CTkFont(size=10),
        text_color="#22C55E",
        wraplength=260,
        justify="left",
    )
    rc_stat1.pack(padx=18, pady=(0, 4), anchor="w")

    rc_stat2 = ctk.CTkLabel(
        right_card,
        text="✓ Tetikleyici farkındalığı, kaçınma yerine yönetme becerisini destekler.",
        font=ctk.CTkFont(size=10),
        text_color="#111827",
        wraplength=260,
        justify="left",
    )
    rc_stat2.pack(padx=18, pady=(0, 10), anchor="w")


# ================== ANA ARAYÜZ ==================
def build_main_ui():
    global main_tabs
    global tab_home, tab_log, tab_cbt, tab_assistant, tab_info, tab_sound
    global tetik_combo, tetik_diger_entry, distress_pre_slider, distress_post_slider
    global not_textbox, kaydet_btn, öneri_label, durum_label, istat_label, grafik_frame
    global tetik_list_frame, sound_list_frame, path_label

    for widget in app.winfo_children():
        widget.destroy()

    app.configure(fg_color=PRIMARY_BG)

    main_tabs = ctk.CTkTabview(app, fg_color=SURFACE_BG)
    main_tabs.pack(fill="both", expand=True, padx=10, pady=10)

    tab_home = main_tabs.add("Ana Sayfa")
    tab_log = main_tabs.add("Tetik Kaydı")
    tab_cbt = main_tabs.add("CBT Araçları")
    tab_assistant = main_tabs.add("Asistan")
    tab_sound = main_tabs.add("Ses Modülü")
    tab_info = main_tabs.add("Bilgi & Ayarlar")

    # ---------- ANA SAYFA ----------
    home_title = ctk.CTkLabel(
        tab_home,
        text=f"Hoş geldin {current_user}, mizofoni yolculuğunda yanındayız.",
        font=ctk.CTkFont(size=22, weight="bold"),
        text_color="#1F2933",
    )
    home_title.pack(anchor="w", pady=(10, 4), padx=10)

    home_sub = ctk.CTkLabel(
        tab_home,
        text=(
            "Bu uygulama; tetikleyici sesleri takip etmek, duygularını anlamak ve "
            "CBT temelli araçlarla seni desteklemek için tasarlandı.\n"
            "Tıbbi tanı koymaz, profesyonel desteğin yerine geçmez."
        ),
        wraplength=860,
        justify="left",
        text_color="#374151",
    )
    home_sub.pack(anchor="w", pady=(0, 14), padx=10)

    quick_frame = ctk.CTkFrame(tab_home, fg_color=PRIMARY_BG, corner_radius=14)
    quick_frame.pack(fill="x", padx=10, pady=10)

    ctk.CTkLabel(
        quick_frame,
        text="Hızlı Kayıt",
        font=ctk.CTkFont(size=16, weight="bold"),
        text_color="#1F2933",
    ).pack(anchor="w", padx=10, pady=(8, 2))

    ctk.CTkLabel(
        quick_frame,
        text=(
            "Tetikleyici bir an yaşadığında aşağıdan hızlıca kaydedebilirsin. "
            "Bu kısa kayıtlar, zaman içinde hangi seslerin seni nasıl etkilediğini daha net görmene yardımcı olur "
            "ve iyileşme sürecini takip etmeni kolaylaştırır. "
            "Bu verileri kullanarak sana daha uygun öneriler sunabiliriz."
        ),
        text_color="#4B5563",
        wraplength=860,
        justify="left",
    ).pack(anchor="w", padx=10, pady=(0, 6))

    form_frame = ctk.CTkFrame(quick_frame, fg_color=SURFACE_BG, corner_radius=12)
    form_frame.pack(fill="x", padx=10, pady=10)

    # --- Tetikleyici seçimi ---
    ctk.CTkLabel(form_frame, text="Tetikleyici Ses:").grid(
        row=0, column=0, sticky="w", padx=6, pady=4
    )
    tetik_combo = ctk.CTkComboBox(
        form_frame,
        values=["Çiğneme", "Tıklatma", "Nefes", "Diğer"],
        width=180,
    )
    tetik_combo.set("Çiğneme")
    tetik_combo.grid(row=0, column=1, padx=6, pady=4, sticky="w")

    tetik_diger_entry = ctk.CTkEntry(
        form_frame,
        placeholder_text="Diğer seçiliyse sesi buraya yaz",
        width=220
    )
    tetik_diger_entry.grid(row=0, column=2, padx=6, pady=4, sticky="w")
    tetik_diger_entry.grid_remove()

    def on_trigger_change(choice):
        if choice == "Diğer":
            tetik_diger_entry.grid()
        else:
            tetik_diger_entry.delete(0, "end")
            tetik_diger_entry.grid_remove()

    tetik_combo.configure(command=on_trigger_change)

    # ================== RAHATSIZLIK DÜZEYİ (SEGMENTED BUTTON) ==================

    # Rahatsızlık önce
    ctk.CTkLabel(form_frame, text="Rahatsızlık düzeyi (önce):").grid(
        row=1, column=0, sticky="w", padx=6, pady=(4, 2)
    )

    distress_pre_slider = ctk.CTkSegmentedButton(
        form_frame,
        values=[str(i) for i in range(11)],
    )
    distress_pre_slider.grid(row=1, column=1, columnspan=2, padx=6, pady=(4, 2), sticky="we")
    distress_pre_slider.set("5")  # varsayılan

    # Rahatsızlık sonra
    ctk.CTkLabel(form_frame, text="Rahatsızlık düzeyi (sonra):").grid(
        row=2, column=0, sticky="w", padx=6, pady=(4, 2)
    )

    distress_post_slider = ctk.CTkSegmentedButton(
        form_frame,
        values=[str(i) for i in range(11)],
    )
    distress_post_slider.grid(row=2, column=1, columnspan=2, padx=6, pady=(4, 2), sticky="we")
    distress_post_slider.set("3")

    # ================== KISA NOT ==================
    ctk.CTkLabel(form_frame, text="Kısa Not / Düşünce:").grid(
        row=3, column=0, sticky="nw", padx=6, pady=(6, 0)
    )

    not_textbox = ctk.CTkTextbox(
        form_frame,
        height=80,
        width=500,
        fg_color="#F3F4F6",
        border_color="#9CA3AF",
        border_width=1,
        corner_radius=8,
        text_color="#111827",
    )
    not_textbox.grid(row=3, column=1, columnspan=2, padx=6, pady=(6, 4), sticky="we")

    kaydet_btn = ctk.CTkButton(
        form_frame,
        text="Kaydet",
        command=kaydet_kayit,
        fg_color=PRIMARY_COLOR,
    )
    kaydet_btn.grid(row=4, column=2, padx=6, pady=8, sticky="e")

    form_frame.grid_columnconfigure(1, weight=1)
    form_frame.grid_columnconfigure(2, weight=0)

    öneri_label = ctk.CTkLabel(quick_frame, text="", wraplength=860, justify="left")
    öneri_label.pack(anchor="w", padx=10, pady=4)

    durum_label = ctk.CTkLabel(quick_frame, text="")
    durum_label.pack(anchor="w", padx=10, pady=2)

    istat_label = ctk.CTkLabel(
        quick_frame,
        text="",
        font=ctk.CTkFont(size=14, weight="bold"),
    )
    istat_label.pack(anchor="w", padx=10, pady=(0, 8))

    grafik_frame = ctk.CTkFrame(tab_home, fg_color=SURFACE_BG, corner_radius=14)
    grafik_frame.pack(fill="both", expand=True, padx=10, pady=10)

    # ---------- TETİK GÜNLÜĞÜ ----------
    ctk.CTkLabel(
        tab_log,
        text="Tetik Günlüğü",
        font=ctk.CTkFont(size=18, weight="bold"),
    ).pack(anchor="w", padx=10, pady=(10, 4))

    ctk.CTkLabel(
        tab_log,
        text="Kaydettiğin tetikleyici anların özetini burada görebilirsin.",
    ).pack(anchor="w", padx=10, pady=(0, 8))

    tetik_list_container = ctk.CTkScrollableFrame(
        tab_log, fg_color=SURFACE_BG, corner_radius=12
    )
    tetik_list_container.pack(fill="both", expand=True, padx=10, pady=10)
    tetik_list_frame = tetik_list_container

    # ---------- CBT ARAÇLARI ----------
    ctk.CTkLabel(
        tab_cbt,
        text="CBT Temelli Araçlar",
        font=ctk.CTkFont(size=18, weight="bold"),
    ).pack(anchor="w", padx=10, pady=(10, 4))

    ctk.CTkLabel(
        tab_cbt,
        text="Nefes egzersizleri, düşünce kayıtları ve iletişim metinleri gibi araçlar.",
        wraplength=860,
        justify="left",
    ).pack(anchor="w", padx=10, pady=(0, 10))

    cbt_tools_frame = ctk.CTkFrame(tab_cbt, fg_color=SURFACE_BG, corner_radius=12)
    cbt_tools_frame.pack(fill="x", padx=10, pady=10)

    def ac_nefes_penceresi():
        win = ctk.CTkToplevel(app)
        win.title("Nefes Egzersizi")
        win.geometry("360x260")
        win.configure(fg_color=PRIMARY_BG)
        ctk.CTkLabel(
            win,
            text=(
                "4-4-6 nefes:\n\n"
                "1) 4 saniye boyunca burundan nefes al\n"
                "2) 4 saniye tut\n"
                "3) 6 saniyede yavaşça ver\n\n"
                "Bunu 6-8 tur tekrarlayabilirsin."
            ),
            justify="left",
            wraplength=320,
        ).pack(padx=16, pady=16)

    def ac_dusunce_kaydi():
        win = ctk.CTkToplevel(app)
        win.title("Düşünce Kaydı")
        win.geometry("420x360")
        win.configure(fg_color=PRIMARY_BG)

        ctk.CTkLabel(win, text="Olay:").pack(anchor="w", padx=10, pady=(10, 0))
        olay = ctk.CTkTextbox(win, height=40)
        olay.pack(fill="x", padx=10)

        ctk.CTkLabel(win, text="Otomatik Düşünce:").pack(anchor="w", padx=10, pady=(10, 0))
        otod = ctk.CTkTextbox(win, height=40)
        otod.pack(fill="x", padx=10)

        ctk.CTkLabel(win, text="Duygu:").pack(anchor="w", padx=10, pady=(10, 0))
        duygu = ctk.CTkTextbox(win, height=40)
        duygu.pack(fill="x", padx=10)

        ctk.CTkLabel(win, text="Daha Dengeli Bir Düşünce Örneği:").pack(anchor="w", padx=10, pady=(10, 0))
        örnek = ctk.CTkLabel(
            win,
            text=(
                "“Bu tepki tamamen kontrolümde değil; bu beni kötü bir insan yapmaz. "
                "Bu sesi yönetmek için adım atıyorum ve bu bile bir ilerleme.”"
            ),
            wraplength=380,
            justify="left",
        )
        örnek.pack(anchor="w", padx=10, pady=(0, 10))

    def ac_iletisim_rehberi():
        win = ctk.CTkToplevel(app)
        win.title("İletişim Rehberleri")
        win.geometry("460x320")
        win.configure(fg_color=PRIMARY_BG)
        metin = (
            "Yakınlarına mizofonini anlatırken kullanabileceğin örnek:\n\n"
            "“Bazı seslere karşı diğer insanlara göre daha hassasım. "
            "Özellikle çiğneme / tıklatma gibi sesler bende yoğun rahatsızlık ve gerginlik yaratıyor. "
            "Bu sana kızgın olduğum anlamına gelmiyor; sinir sistemimin verdiği otomatik bir tepki. "
            "Mümkün olduğunda sesi biraz kısmak veya ortamı ayarlamak benim için çok yardımcı olur.”"
        )
        ctk.CTkLabel(win, text=metin, wraplength=420, justify="left").pack(padx=16, pady=16)

    cbt_btn1 = ctk.CTkButton(cbt_tools_frame, text="Nefes Egzersizi", command=ac_nefes_penceresi)
    cbt_btn2 = ctk.CTkButton(cbt_tools_frame, text="Düşünce Kaydı", command=ac_dusunce_kaydi)
    cbt_btn3 = ctk.CTkButton(cbt_tools_frame, text="İletişim Rehberleri", command=ac_iletisim_rehberi)
    cbt_btn1.pack(side="left", padx=6, pady=6)
    cbt_btn2.pack(side="left", padx=6, pady=6)
    cbt_btn3.pack(side="left", padx=6, pady=6)

    # ---------- ASİSTAN (LLM ENTEGRASYONLU) ----------
    ctk.CTkLabel(
        tab_assistant,
        text="Mizo-BDT Destek Asistanı",
        font=ctk.CTkFont(size=18, weight="bold"),
        text_color="#111827"
    ).pack(anchor="w", padx=10, pady=(10, 4))

    ctk.CTkLabel(
        tab_assistant,
        text=(
            "Yaşadığın tetikleyici durumu aşağıya yaz ve Gönder'e bas.\n"
            "Asistan, mizofoni odağında CBT ilkelerine uygun, kısa ve somut öneriler sunar."
        ),
        wraplength=860,
        justify="left",
        text_color="#4B5563"
    ).pack(anchor="w", padx=10, pady=(0, 8))

    assistant_frame = ctk.CTkFrame(tab_assistant, fg_color=SURFACE_BG, corner_radius=12)
    assistant_frame.pack(fill="both", expand=True, padx=10, pady=10)

    chat_history = ctk.CTkTextbox(
        assistant_frame,
        state="disabled",
        wrap="word",
        fg_color="#F9FAFB",
        text_color="#111827"
    )
    chat_history.pack(fill="both", expand=True, padx=8, pady=(8, 4))

    user_label_font = ctk.CTkFont(size=20, weight="bold")
    bot_label_font = ctk.CTkFont(size=20, weight="bold")

    try:
        chat_history.tag_configure("user_label", font=user_label_font, foreground="#1E3A8A")
        chat_history.tag_configure("bot_label", font=bot_label_font, foreground="#B91C1C")
    except Exception:
        pass

    input_frame = ctk.CTkFrame(assistant_frame, fg_color="transparent")
    input_frame.pack(fill="x", padx=8, pady=(4, 8))

    assistant_entry = ctk.CTkTextbox(
        input_frame,
        height=60,
        fg_color="#EEF2FF",
        text_color="#111827"
    )
    assistant_entry.pack(side="left", fill="both", expand=True, padx=(0, 8), pady=4)

    assistant_entry.placeholder_active = False

    def set_placeholder():
        assistant_entry.configure(state="normal")
        assistant_entry.delete("0.0", "end")
        assistant_entry.insert("0.0", "Mesajınız")
        assistant_entry.configure(text_color="#9CA3AF")
        assistant_entry.placeholder_active = True

    def clear_placeholder(event=None):
        if getattr(assistant_entry, "placeholder_active", False):
            assistant_entry.delete("0.0", "end")
            assistant_entry.configure(text_color="#111827")
            assistant_entry.placeholder_active = False

    set_placeholder()
    assistant_entry.bind("<FocusIn>", clear_placeholder)

    send_btn = ctk.CTkButton(
        input_frame,
        text="Gönder",
        width=110,
        fg_color=PRIMARY_COLOR,
        text_color="#FFFFFF",
        font=ctk.CTkFont(size=14, weight="bold"),
        corner_radius=18
    )
    send_btn.pack(side="right", pady=4)

    def append_chat(role: str, text: str):
        chat_history.configure(state="normal")
        if role == "user":
            try:
                chat_history.insert("end", "SEN: ", "user_label")
            except Exception:
                chat_history.insert("end", "SEN: ")
            chat_history.insert("end", text + "\n")
        else:
            try:
                chat_history.insert("end", "ASİSTAN: ", "bot_label")
            except Exception:
                chat_history.insert("end", "ASİSTAN: ")
            chat_history.insert("end", text + "\n\n")
        chat_history.configure(state="disabled")
        chat_history.see("end")

    def send_to_ai(message: str):
        try:
            payload = {
                "message": message,
                "language": "tr",
                "cbt_stage": "baseline",
                "intensity": 7
            }
            resp = requests.post(AI_CHAT_API_URL, json=payload, timeout=60)
            if resp.ok:
                data_json = resp.json()
                reply = (data_json.get("reply") or "").strip()
                if not reply:
                    reply = "Şu anda net bir yanıt üretemedim, biraz sonra tekrar deneyebilirsin."
            else:
                reply = f"Asistan şu an yanıt veremedi (HTTP {resp.status_code})."
        except Exception:
            reply = (
                "Asistan servisine bağlanırken bir sorun oluştu. "
                "Lütfen Mizo-BDT AI servisinin ve Ollama'nın açık olduğundan emin ol."
            )

        def update_ui():
            append_chat("bot", reply)
            send_btn.configure(state="normal", text="Gönder")

        app.after(0, update_ui)

    def assistant_send():
        if getattr(assistant_entry, "placeholder_active", False):
            return
        text = assistant_entry.get("0.0", "end").strip()
        if not text:
            return

        assistant_entry.delete("0.0", "end")
        assistant_entry.placeholder_active = False

        append_chat("user", text)
        send_btn.configure(state="disabled", text="Bekle...")

        t = threading.Thread(target=send_to_ai, args=(text,), daemon=True)
        t.start()

    send_btn.configure(command=assistant_send)

    def on_key(event):
        if event.keysym == "Return" and not (event.state & 0x0001):
            assistant_send()
            return "break"
    assistant_entry.bind("<KeyPress>", on_key)

    append_chat(
        "bot",
        "Merhaba, ben Mizo-BDT Asistanıyım. Mizofoni ile ilgili zorlayıcı anlarını yazabilirsin; "
        "sana kısa ve uygulanabilir öneriler sunarım."
    )

    # ---------- SES MODÜLÜ ----------
    ctk.CTkLabel(
        tab_sound,
        text="Ses Modülü",
        font=ctk.CTkFont(size=18, weight="bold"),
    ).pack(anchor="w", padx=10, pady=(10, 4))

    ctk.CTkLabel(
        tab_sound,
        text=(
            "Bu bölümde, seni tetikleyen veya kontrollü çalışmak istediğin sesleri yükleyebilirsin.\n"
            "Sesler kullanıcı hesabına özel klasörde saklanır."
        ),
        wraplength=860,
        justify="left",
    ).pack(anchor="w", padx=10, pady=(0, 10))

    sound_btn_frame = ctk.CTkFrame(tab_sound, fg_color=SURFACE_BG, corner_radius=12)
    sound_btn_frame.pack(fill="x", padx=10, pady=10)

    upload_btn = ctk.CTkButton(sound_btn_frame, text="Ses Yükle", command=upload_sound)
    upload_btn.pack(anchor="w", padx=10, pady=8)

    sound_list_frame = ctk.CTkScrollableFrame(
        tab_sound, fg_color=SURFACE_BG, corner_radius=12
    )
    sound_list_frame.pack(fill="both", expand=True, padx=10, pady=10)

    # ---------- BİLGİ & AYARLAR ----------
    ctk.CTkLabel(
        tab_info,
        text="Bilgi & Ayarlar",
        font=ctk.CTkFont(size=18, weight="bold"),
    ).pack(anchor="w", padx=10, pady=(10, 4))

    info_text = (
        "Bu uygulama, mizofoni yaşayan bireyleri desteklemek amacıyla geliştirilmiş bir prototiptir.\n\n"
        "- Giriş sistemi MongoDB üzerinden çalışır.\n"
        "- Kayıtlar kullanıcı bazlı olarak yerel klasörde tutulur (MizofoniExports/<kullanıcı_adı>).\n"
        "- İleride kayıtlar da veritabanına taşınabilir.\n"
        "- Uygulama tıbbi tanı koymaz; profesyonel desteğin yerine geçmez."
    )
    ctk.CTkLabel(tab_info, text=info_text, wraplength=860, justify="left").pack(
        anchor="w", padx=10, pady=(0, 10)
    )

    if USER_DIR:
        path_label = ctk.CTkLabel(
            tab_info,
            text=f"Veri klasörü: {USER_DIR}",
            wraplength=860,
            justify="left",
        )
        path_label.pack(anchor="w", padx=10, pady=(0, 10))
    else:
        path_label = None

    update_frame = ctk.CTkFrame(tab_info, fg_color=SURFACE_BG, corner_radius=12)
    update_frame.pack(fill="x", padx=10, pady=10)

    ctk.CTkLabel(
        update_frame,
        text="Hesap Bilgilerini Güncelle",
        font=ctk.CTkFont(size=16, weight="bold"),
    ).grid(row=0, column=0, columnspan=3, sticky="w", padx=10, pady=(8, 4))

    # --- KULLANICI ADI GÜNCELLEME (KULLANICI ADI ÜSTTE) ---
    ctk.CTkLabel(update_frame, text="Yeni kullanıcı adı:").grid(
        row=1, column=0, sticky="w", padx=10, pady=(10, 4)
    )
    new_username_entry = ctk.CTkEntry(update_frame)
    new_username_entry.grid(row=1, column=1, padx=10, pady=(10, 4), sticky="we")

    ctk.CTkLabel(update_frame, text="Şifre:").grid(
        row=2, column=0, sticky="w", padx=10, pady=4
    )

    username_pwd_frame = ctk.CTkFrame(update_frame, fg_color="transparent")
    username_pwd_frame.grid(row=2, column=1, padx=10, pady=4, sticky="we")

    current_pass_for_username = ctk.CTkEntry(username_pwd_frame, show="*")
    current_pass_for_username.pack(side="left", fill="x", expand=True)

    username_pwd_visible = {"v": False}

    def toggle_username_pwd():
        username_pwd_visible["v"] = not username_pwd_visible["v"]
        if username_pwd_visible["v"]:
            current_pass_for_username.configure(show="")
            username_eye_btn.configure(text="🙈")
        else:
            current_pass_for_username.configure(show="*")
            username_eye_btn.configure(text="👁")

    username_eye_btn = ctk.CTkButton(
        username_pwd_frame,
        text="👁",
        width=30,
        command=toggle_username_pwd,
        fg_color="transparent",
        text_color="#6B7280",
        hover_color="#E5E7EB",
    )
    username_eye_btn.pack(side="left", padx=(6, 0))

    username_update_feedback = ctk.CTkLabel(update_frame, text="")
    username_update_feedback.grid(
        row=3, column=0, columnspan=3, sticky="w", padx=10, pady=(0, 4)
    )

    def handle_username_update():
        global current_user
        old_pass = current_pass_for_username.get().strip()
        new_username = new_username_entry.get().strip()
        success, msg = update_username_in_db(current_user, old_pass, new_username)
        username_update_feedback.configure(text=msg)
        if success:
            init_user_files(new_username)
            verileri_yukle()
            current_user = new_username
            home_title.configure(
                text=f"Hoş geldin {current_user}, mizofoni yolculuğunda yanındayız."
            )
            if USER_DIR and path_label is not None:
                path_label.configure(text=f"Veri klasörü: {USER_DIR}")

    ctk.CTkButton(
        update_frame,
        text="Kullanıcı adını güncelle",
        command=handle_username_update,
        fg_color=PRIMARY_COLOR,
        width=180
    ).grid(row=1, column=2, rowspan=2, padx=10, pady=4, sticky="e")

    # --- ŞİFRE GÜNCELLEME ALANI (GÖZ İKONLU) ---
    ctk.CTkLabel(update_frame, text="Mevcut şifre:").grid(
        row=4, column=0, sticky="w", padx=10, pady=(10, 4)
    )

    current_pwd_frame = ctk.CTkFrame(update_frame, fg_color="transparent")
    current_pwd_frame.grid(row=4, column=1, padx=10, pady=(10, 4), sticky="we")

    current_pass_for_pwd = ctk.CTkEntry(current_pwd_frame, show="*")
    current_pass_for_pwd.pack(side="left", fill="x", expand=True)

    current_pwd_visible = {"v": False}

    def toggle_current_pwd():
        current_pwd_visible["v"] = not current_pwd_visible["v"]
        if current_pwd_visible["v"]:
            current_pass_for_pwd.configure(show="")
            current_eye_btn.configure(text="🙈")
        else:
            current_pass_for_pwd.configure(show="*")
            current_eye_btn.configure(text="👁")

    current_eye_btn = ctk.CTkButton(
        current_pwd_frame,
        text="👁",
        width=30,
        command=toggle_current_pwd,
        fg_color="transparent",
        text_color="#6B7280",
        hover_color="#E5E7EB",
    )
    current_eye_btn.pack(side="left", padx=(6, 0))

    ctk.CTkLabel(update_frame, text="Yeni şifre:").grid(
        row=5, column=0, sticky="w", padx=10, pady=4
    )

    new_pwd_frame = ctk.CTkFrame(update_frame, fg_color="transparent")
    new_pwd_frame.grid(row=5, column=1, padx=10, pady=4, sticky="we")

    new_pass_entry = ctk.CTkEntry(new_pwd_frame, show="*")
    new_pass_entry.pack(side="left", fill="x", expand=True)

    new_pwd_visible = {"v": False}

    def toggle_new_pwd():
        new_pwd_visible["v"] = not new_pwd_visible["v"]
        if new_pwd_visible["v"]:
            new_pass_entry.configure(show="")
            new_eye_btn.configure(text="🙈")
        else:
            new_pass_entry.configure(show="*")
            new_eye_btn.configure(text="👁")

    new_eye_btn = ctk.CTkButton(
        new_pwd_frame,
        text="👁",
        width=30,
        command=toggle_new_pwd,
        fg_color="transparent",
        text_color="#6B7280",
        hover_color="#E5E7EB",
    )
    new_eye_btn.pack(side="left", padx=(6, 0))

    pwd_update_feedback = ctk.CTkLabel(update_frame, text="")
    pwd_update_feedback.grid(row=6, column=0, columnspan=3, sticky="w", padx=10, pady=(0, 4))

    def handle_password_update():
        old_p = current_pass_for_pwd.get().strip()
        new_p = new_pass_entry.get().strip()
        success, msg = update_password_in_db(current_user, old_p, new_p)
        pwd_update_feedback.configure(text=msg)

    ctk.CTkButton(
        update_frame,
        text="Şifreyi güncelle",
        command=handle_password_update,
        fg_color=PRIMARY_COLOR,
        width=150
    ).grid(row=4, column=2, rowspan=2, padx=10, pady=4, sticky="e")

    update_frame.grid_columnconfigure(1, weight=1)

    ctk.CTkButton(
        tab_info,
        text="Çıkış Yap",
        command=logout,
        fg_color="#EF4444",
        hover_color="#DC2626",
        width=120,
    ).pack(anchor="w", padx=10, pady=(4, 16))

    verileri_yukle()


# ================== BAŞLAT ==================
build_login_ui()
app.mainloop()




