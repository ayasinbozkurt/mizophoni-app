import os
import google.generativeai as genai
from django.conf import settings
from django.db.models import Avg, Count, Q
from datetime import timedelta
from django.utils.timezone import now
from diary.models import Trigger, MoodEntry, SymptomHistory, CopingStrategy

# Configure Gemini API
genai.configure(api_key=settings.GEMINI_API_KEY)

class AISuggestionService:
    @staticmethod
    def get_suggestions(trigger_data, user=None):
        """
        Analyzes trigger data and returns personalized suggestions using Gemini.
        Tarihsel verilere dayalı kişiselleştirilmiş öneriler.
        """
        # Use Gemini 2.5 Flash for higher-quality, concise suggestions
        model = genai.GenerativeModel('models/gemini-2.5-flash')
        
        # Kullanıcı tarihçesinden veri toplayalım
        historical_context = ""
        if user:
            historical_context = AISuggestionService._build_user_history_context(user)
        
        prompt = (
            f"Sen bir mizofoni uzmanısın. Şu tetikleyici verisini analiz et: "
            f"Ses kaynağı: {trigger_data['sound_source']}, Yoğunluk: {trigger_data['intensity']}/10, "
            f"Duygusal tepki: {trigger_data['emotional_response']}. "
            f"{historical_context}"
            f"Bu tetikleyiciye karşı uygulanabilir 'çözüm ve önlemler' şeklinde 3-5 kısa, net öneri ver. "
            f"BDT (maruz bırakma, bilişsel yeniden yapılandırma, dikkat odak değiştirme) ve günlük yaşam pratiklerini kullan. "
            f"Yanıtın sadece madde madde bir liste olsun."
        )
        
        try:
            response = model.generate_content(prompt)
            # Split by lines and clean up bullets/numbers
            text = getattr(response, 'text', '') or ''
            suggestions = [
                line.strip().strip('-•').strip('1234567890. ').strip()
                for line in text.split('\n') if line.strip()
            ]
            # Return up to 5 concise items
            return suggestions[:5]
        except Exception as e:
            print(f"Gemini API Error (suggestions): {e}")
            return [
                "Derin nefes egzersizleri yapın.",
                "Gürültü engelleyici kulaklık kullanın.",
                "Dikkatinizi başka bir yöne odaklayın."
            ]

    @staticmethod
    def _build_user_history_context(user):
        """Kullanıcının geçmiş verilerine dayanarak bağlam oluştur."""
        thirty_days_ago = now() - timedelta(days=30)
        
        # En sık tetikleyicileri bul
        top_triggers = Trigger.objects.filter(
            user=user, timestamp__gte=thirty_days_ago
        ).values('sound_source').annotate(count=Count('id')).order_by('-count')[:3]
        
        # En etkili başa çıkma stratejilerini bul
        top_strategies = CopingStrategy.objects.filter(
            trigger__user=user, trigger__timestamp__gte=thirty_days_ago
        ).values('strategy_name').annotate(
            avg_effectiveness=Avg('effectiveness')
        ).order_by('-avg_effectiveness')[:3]
        
        # Ortalama ruh hali
        avg_mood = MoodEntry.objects.filter(
            user=user, date__gte=(now().date() - timedelta(days=30))
        ).aggregate(avg=Avg('mood_score'))['avg']
        
        context = "\n"
        if top_triggers:
            context += "Sık tetikleyiciler: " + ", ".join([t['sound_source'] for t in top_triggers]) + ". "
        if top_strategies:
            context += "Geçmişte etkili olan stratejiler: " + ", ".join([s['strategy_name'] for s in top_strategies]) + ". "
        if avg_mood:
            context += f"Son 30 günün ortalama ruh hali: {avg_mood:.1f}/5. "
        
        return context

    @staticmethod
    def get_cbt_guide_response(message, user=None, step=None, context=None):
        """
        AI Rehber Rolü: Mizofoni konusunda uzmanlaşmış BDT asistanı
        Kullanıcıya tetiklenme olayından sonra "Otomatik Düşünce Kaydı" tutmasına rehberlik eder.
        
        Adımlar:
        1. olay - Tetiklenmenin nerede ve ne zaman olduğu
        2. tetikleyici - Hangi ses tetikledi
        3. duygu_beden - Ne hissettikleri (duygu şiddeti 1-10)
        4. otomatik_dusunce - Zihninden ışık hızıyla geçen düşünce
        5. bilissel_carpitma - Düşüncenin türü analizi
        6. alternatif_dusunce - Daha nötr alternatif düşünce
        """
        system_prompt = (
            "Sen, Mizofoni konusunda uzmanlaşmış bir BDT (Bilişsel Davranışçı Terapi) asistanısın. "
            "Görevin, kullanıcının yaşadığı bir tetiklenme olayından sonra 'Otomatik Düşünce Kaydı' tutmasına rehberlik etmektir.\n\n"
            "ÖNEMLİ KURALLAR:\n"
            "- Asla yargılama. Tavsiye vermeden önce kullanıcının duygusunu onayla (Validasyon).\n"
            "- Sırada bulunduğu adımda kalarak derin bir çalışma yap.\n"
            "- Empatik ve destekleyici bir dil kullan.\n"
            "- Türkçe yanıt ver."
        )
        
        if not getattr(settings, "GEMINI_API_KEY", None):
            return None

        model = genai.GenerativeModel('models/gemini-2.5-flash')
        
        # Adım-spesifik prompt oluştur
        step_prompts = {
            "olay": (
                "Kullanıcıya soruyor: 'Tetiklenmenin tam olarak nerede ve ne zaman olduğunu anlatır mısın? "
                "(Örn: Bugün öğle saatlerinde ofiste, ailemle sofraya oturduğunda, vs.)' "
                "Kullanıcının yanıtını dinle ve bir sonraki adıma geçmek için kısaca doğrula."
            ),
            "tetikleyici": (
                "Kullanıcıya soruyor: 'Tam olarak hangi ses bu durumu başlattı? "
                "(Çiğneme, tıkırtı, nefes vb.) Açıkla bana.' "
                "Yanıtını alıp, sesin özelliklerini daha iyi anlamak için bir soru daha sor (eğer gerekirse) "
                "ve sonra bir sonraki adıma geç."
            ),
            "duygu_beden": (
                "Kullanıcıya sorular sor:\n"
                "1. 'O an ne hissettim?' (Örn: öfke, iğrenme, çaresizlik, panik)\n"
                "2. 'Bedenimde neler oldu?' (Örn: çene sıkması, sıcaklık artışı, titreme)\n"
                "3. 'Bu duygunu 1-10 arası puanlandırırsan kaç olur?'\n"
                "Yanıtlarını onaylayarak, 'Bu hisleri yaşamış olmak tamamen doğal ve anlaşılır' mesajını ver."
            ),
            "otomatik_dusunce": (
                "Kullanıcıya soruyor: 'O ses geldiğinde zihninden ışık hızıyla geçen ilk cümle neydi? "
                "Bir örnek: \"Beni rahatsız etmek için yapıyor\", \"Buradan asla kaçamayacağım\", "
                "\"Bu ses çok uzun sürecek, katlanamayacağım\", vb.' "
                "Kullanıcının cevabını dikkatle dinle ve yazılı hale getir."
            ),
            "bilissel_carpitma": (
                "Kullanıcının otomat düşüncesini analiz et ve şu kategorilerden birini açıkla:\n"
                "- ZİHİN OKUMA: Diğer insanların niyetlerini biliyor gibi davranmak (Örn: 'Beni rahatsız etmek için yapıyor')\n"
                "- FELAKETLEŞTİRME: Durumu en kötü ihtimale çekmek (Örn: 'Katlanamayacağım, kontrolümü kaybedeceğim')\n"
                "- YA HEP YA HİÇ: Siyah-beyaz düşünme (Örn: 'Bu hiç düzelmeyecek, tamamen hoppa oldum')\n"
                "- KİŞİSELLEŞTİRME: Kontrol dışı olayları kişiye almanın (Örn: 'Bana karşı yapılıyor')\n\n"
                "Bu analizi yaparak, düşüncenin neden sorunlu olduğunu açıkla ve doğru anlaşıldığını doğrula."
            ),
            "alternatif_dusunce": (
                "Kullanıcıyla birlikte otomat düşüncenin doğruluğunu sorgula:\n"
                "1. 'Bu düşüncenin gerçekte ne kadarı doğru?'\n"
                "2. 'Bunu kanıtlayan neler var?'\n"
                "3. 'Ama karşı bir bakış açısı var mı?'\n\n"
                "Sonra, daha nötr ve gerçekçi bir alternatif düşünce geliştir:\n"
                "Örn: 'Bu ses onun biyolojik bir süreci, benimle ilgili değil.'\n"
                "'Zor olsa da bunu tolere edebilirim ve geçici.'\n"
                "'Bu durumda panik yapmak normal ama kontrol haldeydim.'\n\n"
                "Daha gerçekçi düşüncelemeleri, ılımlı bir şekilde, birlikte oluşturun."
            ),
        }
        
        # Context bilgilerini prompt'a ekle
        context_info = ""
        if context:
            context_info = "\n\nTETİKLENME BAĞLAMI (BU BİLGİLERİ ANALIZINE KATLA):\n"
            if context.get('trigger_event'):
                context_info += f"- Olay Açıklaması: {context['trigger_event']}\n"
            if context.get('event_location'):
                context_info += f"- Mekan: {context['event_location']}\n"
            if context.get('event_time'):
                context_info += f"- Zaman: {context['event_time']}\n"
            if context.get('sound_source'):
                context_info += f"- Ses Türü: {context['sound_source']}\n"
            if context.get('intensity_score'):
                context_info += f"- Ses Şiddeti: {context['intensity_score']}/10\n"
            if context.get('emotions'):
                context_info += f"- Duygular: {', '.join(context['emotions'])}\n"
            if context.get('physical_response'):
                context_info += f"- Bedensel Tepki: {context['physical_response']}\n"
            if context.get('emotion_intensity'):
                context_info += f"- Duygusal Şiddet: {context['emotion_intensity']}/10\n"
        
        # Step kontrolü - eğer önceki yanıtlar varsa bağlam ekle
        prompt_for_step = step_prompts.get(step, system_prompt)
        
        full_prompt = f"{system_prompt}{context_info}\n\nŞu aşamada bulunuyorsun: {step}\n\nTalimat:\n{prompt_for_step}\n\nKullanıcı: {message}"
        
        try:
            response = model.generate_content(full_prompt)
            if response and getattr(response, "text", None):
                content = response.text.strip()
                if content:
                    return content
        except Exception as e:
            print(f"Gemini API Error (CBT guide): {e}")
            return None

        return None

    @staticmethod
    def get_chat_response(message, user=None):
        """
        Generates a response for a general chat message using Gemini.
        """
        system_prompt = (
            "Sen Mizo-BDT uygulamasının AI destek asistanısın. Görevin mizofoni (sese duyarlılık) "
            "konusunda kullanıcılara destek olmak, sorularını yanıtlamak ve BDT temelli öneriler sunmaktır. "
            "Empatik, destekleyici ve bilgilendirici bir dil kullan. Kullanıcı sana bir soru sorduğunda "
            "doğrudan yanıt ver, sadece soruyla karşılık verme. Yanıtlarını Türkçe olarak ver."
        )
        
        if not getattr(settings, "GEMINI_API_KEY", None):
            return None

        model = genai.GenerativeModel('models/gemini-2.5-flash')

        try:
            response = model.generate_content(f"{system_prompt}\n\nKullanıcı: {message}")
            if response and getattr(response, "text", None):
                content = response.text.strip()
                if content:
                    return content
        except Exception as e:
            print(f"Gemini API Error (chat): {e}")
            return None

        return None

    @staticmethod
    def get_personalized_recommendations(user):
        """
        Kullanıcının geçmiş verilerine dayanarak kişiselleştirilmiş öneriler üret.
        """
        # Recommendations should use Gemini 2.5 Flash for better quality
        model = genai.GenerativeModel('models/gemini-2.5-flash')
        
        # Kullanıcı verilerini topla
        thirty_days_ago = now() - timedelta(days=30)
        
        # En zorlayıcı triggers
        difficult_triggers = Trigger.objects.filter(
            user=user, timestamp__gte=thirty_days_ago
        ).order_by('-intensity')[:5]
        
        # En düşük etkili stratejiler
        symptom_severity = SymptomHistory.objects.filter(
            user=user, date__gte=(now().date() - timedelta(days=30))
        ).aggregate(avg=Avg('severity'))['avg']
        
        # Terapi uyumluluğu
        recent_sessions = CopingStrategy.objects.filter(
            trigger__user=user, trigger__timestamp__gte=thirty_days_ago
        ).count()
        
        data_context = f"""
        Son 30 günün analizi:
        - En zorlayıcı sesler: {', '.join([t.sound_source for t in difficult_triggers])}
        - Ortalama semptom şiddeti: {symptom_severity or 0:.1f}/4
        - Kaydedilen başa çıkma girişimi: {recent_sessions}
        """
        
        prompt = (
            f"Mizofoni hastası bir kullanıcı için aşağıdaki verilere dayanarak 5 adet "
            f"pratik ve uygulanabilir kişiselleştirilmiş tavsiye ver:\n{data_context}\n"
            f"Her tavsiye kısa, açık ve uygundur. Yanıtını madde işareti ile listele."
        )
        
        try:
            response = model.generate_content(prompt)
            # Normalize bullet/list style responses to a clean array
            text = getattr(response, 'text', '') or ''
            recommendations = [
                line.strip().strip('-•').strip()
                for line in text.split('\n')
                if line.strip()
            ]
            return recommendations[:5] if recommendations else []
        except Exception as e:
            print(f"Gemini API Error (recommendations): {e}")
            return [
                "Günlük ruh halinizi ve stres seviyenizi kaydetmeye devam edin.",
                "En etkili başa çıkma stratejilerinizi belirleyin ve düzenli olarak uygulamaya özen gösterin.",
                "BDT egzersizlerini haftada en az 3 gün yapın.",
                "Yeterli uyku ve egzersiz yapmaya özen gösterin.",
                "Stres yönetimi için meditasyon veya derin nefes alıştırmaları deneyin."
            ]

    @staticmethod
    def analyze_progress(user):
        """
        Kullanıcının ilerlemesini analiz et ve özet verilen dönem analizi.
        """
        thirty_days_ago = now() - timedelta(days=30)
        
        # Tetikleyici yoğunluğunun değişimi
        early_month_triggers = Trigger.objects.filter(
            user=user, 
            timestamp__gte=thirty_days_ago - timedelta(days=15),
            timestamp__lt=thirty_days_ago - timedelta(days=8)
        ).aggregate(avg_intensity=Avg('intensity'))['avg_intensity']
        
        recent_triggers = Trigger.objects.filter(
            user=user, 
            timestamp__gte=now() - timedelta(days=7)
        ).aggregate(avg_intensity=Avg('intensity'))['avg_intensity']
        
        # Strateji etkinliğinin değişimi
        avg_strategy_effectiveness = CopingStrategy.objects.filter(
            trigger__user=user,
            trigger__timestamp__gte=thirty_days_ago
        ).aggregate(avg=Avg('effectiveness'))['avg']
        
        # Ruh hali trendı
        mood_trend = MoodEntry.objects.filter(
            user=user,
            date__gte=now().date() - timedelta(days=30)
        ).aggregate(avg=Avg('mood_score'))['avg']
        
        return {
            "early_month_avg_intensity": early_month_triggers or 0,
            "recent_avg_intensity": recent_triggers or 0,
            "avg_strategy_effectiveness": avg_strategy_effectiveness or 0,
            "mood_trend": mood_trend or 0,
            "intensity_improvement": (early_month_triggers - recent_triggers) if early_month_triggers and recent_triggers else 0
        }
