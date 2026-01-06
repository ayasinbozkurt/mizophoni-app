from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions
from django.db.models import Count, Avg, F
from django.db.models.functions import TruncDate
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.contrib import messages
import json
import random

# Modellerin import edildiği yer
from diary.models import Trigger
from cbt.models import UserCBTProgress
from .models import TherapySession, Story, Tag  # Story ve Tag buraya eklendi

# Formun import edildiği yer
from .forms import StoryForm

# --- MEVCUT API VE DASHBOARD VIEW'LARI ---

def bdt_landing_page(request):
    """BDT Modülü Landing Sayfası"""
    return render(request, 'api/bdt_landing.html')

def bdt_guide_page(request):
    """BDT Otomatik Düşünce Kaydı sayfası"""
    return render(request, 'api/bdt_guide.html', {
        'user': request.user
    })

class TriggerStatsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, *args, **kwargs):
        user = request.user
        source_stats = Trigger.objects.filter(user=user).values('sound_source').annotate(count=Count('id'), avg_intensity=Avg('intensity')).order_by('-count')
        date_stats = Trigger.objects.filter(user=user).annotate(date=TruncDate('timestamp')).values('date').annotate(count=Count('id'), avg_intensity=Avg('intensity')).order_by('date')
        return Response({
            'source_stats': source_stats,
            'date_stats': date_stats
        })

class APIRootView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, *args, **kwargs):
        return Response({
            "message": "Mizofoni BDT API'sine Hoş Geldiniz",
            "endpoints": {
                "users": "/api/users/",
                "diary": "/api/diary/",
                "cbt": "/api/cbt/",
                "stats": "/api/stats/",
            }
        })

@login_required(login_url='/users/login/')
def test_view(request):
    return render(request, 'api/dashboard.html', {'user': {'username': 'TestUser'}, 'total_triggers': 0, 'avg_intensity': 0, 'completed_exercises': 0})

@login_required(login_url='/users/login/')
def exercise_stats_page(request, exercise_id):
    """Egzersiz istatistikleri ve BDT landing sayfası"""
    from cbt.models import CBTExercise, UserCBTProgress
    
    exercise = get_object_or_404(CBTExercise, id=exercise_id)
    user_progress = UserCBTProgress.objects.filter(user=request.user, exercise=exercise).first()
    
    context = {
        'exercise': exercise,
        'user_progress': user_progress,
        'user': request.user
    }
    return render(request, 'api/bdt_landing.html', context)
@login_required(login_url='/users/login/')
def home_page(request):
    user = request.user
    source_stats = list(Trigger.objects.filter(user=user).values('sound_source').annotate(count=Count('id')).order_by('-count')[:5])
    
    all_triggers = Trigger.objects.filter(user=user).order_by('timestamp')
    date_counts = {}
    for t in all_triggers:
        d = t.timestamp.date()
        date_counts[d] = date_counts.get(d, 0) + 1
    
    date_stats = [{'date': d, 'count': c} for d, c in sorted(date_counts.items())]
    total_triggers = all_triggers.count()
    
    intensities = [t.intensity for t in all_triggers if t.intensity is not None]
    avg_intensity = sum(intensities) / len(intensities) if intensities else 0
    
    cbt_completed = len([p for p in UserCBTProgress.objects.filter(user=user) if p.completed])
    therapy_completed = TherapySession.objects.filter(user=user).count()
    completed_exercises = cbt_completed + therapy_completed
    
    context = {
        'source_stats': source_stats,
        'date_stats': date_stats,
        'total_triggers': total_triggers,
        'avg_intensity': avg_intensity,
        'completed_exercises': completed_exercises,
    }
    return render(request, 'api/dashboard.html', context)

@login_required(login_url='/users/login/')
def diary_page(request):
    from diary.models import Trigger
    triggers = Trigger.objects.filter(user=request.user).order_by('-timestamp')
    return render(request, 'api/diary.html', {'triggers': triggers})

@login_required(login_url='/users/login/')
def exercises_page(request):
    from cbt.models import CBTModule
    modules = CBTModule.objects.exclude(title="Uzun Vadeli İyileşme").prefetch_related('exercises')
    return render(request, 'api/exercises.html', {'modules': modules})

@login_required(login_url='/users/login/')
def stats_page(request):
    return render(request, 'api/stats.html')

@login_required(login_url='/users/login/')
def ai_chat_page(request):
    return render(request, 'api/ai_chat.html')

@login_required(login_url='/users/login/')
def exposure_therapy_page(request):
    return render(request, 'api/exposure_therapy.html', {'user': request.user})

@login_required(login_url='/users/login/')
def exercise_detail(request, exercise_id):
    from cbt.models import CBTExercise, UserCBTProgress
    exercise = get_object_or_404(CBTExercise, id=exercise_id)
    if request.method == 'POST':
        response_text = request.POST.get('response')
        UserCBTProgress.objects.update_or_create(
            user=request.user,
            exercise=exercise,
            defaults={'response': response_text, 'completed': True}
        )
        return redirect('exercises-page')
    return render(request, 'api/exercise_detail.html', {'exercise': exercise})

@login_required(login_url='/users/login/')
def sound_blending_page(request):
    return render(request, 'api/sound_blending.html', {'user': request.user})

@csrf_exempt
@login_required(login_url='/users/login/')
def complete_session(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            session_type = data.get('session_type')
            duration = data.get('duration')
            if session_type and duration:
                TherapySession.objects.create(
                    user=request.user,
                    session_type=session_type,
                    duration=int(duration)
                )
                return JsonResponse({'status': 'success'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    return JsonResponse({'status': 'error', 'message': 'Invalid request'}, status=400)


# --- TOPLULUK (COMMUNITY) VIEW'LARI ---

ADJECTIVES = ['Mutlu', 'Düşünceli', 'Cesur', 'Sessiz', 'Gezgin', 'Mavi', 'Hızlı', 'Sakin', 'Umutlu']
NOUNS = ['Panda', 'Kedi', 'Anka', 'Kartal', 'Yolcu', 'Bulut', 'Nehir', 'Dağ', 'Koala']

def generate_anon_id():
    return f"{random.choice(ADJECTIVES)} {random.choice(NOUNS)}"

# --- views.py dosyanın community_page fonksiyonunu bununla değiştir ---
@login_required(login_url='/users/login/')
def community_page(request):
    if request.method == "POST":
        form = StoryForm(request.POST)
        
        if form.is_valid():
            try:
                story = form.save(commit=False)
                story.user = request.user 
                story.anon_id = generate_anon_id()
                story.status = Story.Status.APPROVED 
                story.save()

                # --- KRİTİK NOKTA: Veriyi Yakalama ---
                manual_tags = request.POST.getlist('secilen_etiketler')
                
                # EĞER HTML'DEN VERİ GELMİYORSA EKRANA UYARI BAS
                if not manual_tags:
                    messages.error(request, "DİKKAT: Hiçbir etiket seçilmemiş veya veri sunucuya ulaşmamış! (Liste Boş)")
                else:
                    # Gelen veriyi ekrana yazdıralım ki ne geldiğini görelim
                    messages.info(request, f"DEBUG: Sunucuya ulaşan etiketler: {manual_tags}")

                TAG_MAP = {
                    'basari': 'Başarı',
                    'farkindalik': 'Farkındalık',
                    'maruz-birakma': 'Maruz Bırakma',
                    'motivasyon': 'Motivasyon',
                    'soru': 'Soru ve Tavsiye',
                    'surec': 'Süreç'
                }

                if manual_tags:
                    for t_slug in manual_tags:
                        tag_name = TAG_MAP.get(t_slug, t_slug.title())
                        tag_obj, created = Tag.objects.get_or_create(
                            slug=t_slug,
                            defaults={'name': tag_name} 
                        )
                        story.tags.add(tag_obj)
                    
                    # İşlem sonunda veritabanını kontrol edip kullanıcıya söyleyelim
                    kayitli_sayi = story.tags.count()
                    if kayitli_sayi > 0:
                        messages.success(request, f"Hikaye ve {kayitli_sayi} etiket başarıyla kaydedildi! 🚀")
                    else:
                        messages.warning(request, "Hikaye kaydedildi ama etiketler eklenemedi (DB Hatası).")

                return redirect("community-page")
            
            except Exception as e:
                messages.error(request, f"Bir hata oluştu: {e}")
        else:
            messages.error(request, f"Form hatası: {form.errors}")
    
    else:
        form = StoryForm()

    # Filtreleme Kısmı (Aynı kalıyor)
    filter_tags = request.GET.getlist("tag") 
    qs = Story.objects.filter(status=Story.Status.APPROVED).prefetch_related("tags").order_by("-created_at")

    if filter_tags:
        qs = qs.filter(tags__slug__in=filter_tags).distinct()

    tags = Tag.objects.all().order_by("name")
    
    return render(request, "api/community.html", {
        "form": form,
        "stories": qs,
        "tags": tags,
    })
   
@login_required(login_url='/users/login/')
def story_detail(request, pk: int):
    story = get_object_or_404(Story.objects.prefetch_related("tags"), pk=pk, status=Story.Status.APPROVED)
    return render(request, "api/community_detail.html", {"story": story})

@require_POST
@login_required(login_url='/users/login/')
def story_helpful(request, pk: int):
    story = get_object_or_404(Story, pk=pk)
    Story.objects.filter(pk=pk).update(helpful_count=F("helpful_count") + 1)
    return redirect(request.META.get('HTTP_REFERER', 'community-page'))