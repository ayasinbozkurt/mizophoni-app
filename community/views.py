import random
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import F
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from .forms import StoryForm
from .models import Story, Tag

# Anonim isimler
ADJECTIVES = ['Mutlu', 'Düşünceli', 'Cesur', 'Sessiz', 'Gezgin', 'Mavi', 'Hızlı', 'Sakin', 'Umutlu']
NOUNS = ['Panda', 'Kedi', 'Anka', 'Kartal', 'Yolcu', 'Bulut', 'Nehir', 'Dağ', 'Koala']

def generate_anon_id():
    return f"{random.choice(ADJECTIVES)} {random.choice(NOUNS)}"

@login_required
def community_page(request):
    # --- POST İSTEĞİ (KAYIT) ---
    if request.method == "POST":
        form = StoryForm(request.POST)
        if form.is_valid():
            try:
                story = form.save(commit=False)
                story.user = request.user 
                story.anon_id = generate_anon_id()
                story.status = Story.Status.APPROVED # Direkt onayla
                story.save()

                # HTML'den gelen etiketleri al (name="tags")
                manual_tags = request.POST.getlist('tags')
                
                # Etiketleri ekle
                if manual_tags:
                    # Slug'ı eşleşen etiketleri veritabanından bul
                    tags_to_add = Tag.objects.filter(slug__in=manual_tags)
                    # Bulunanları hikayeye ekle
                    story.tags.set(tags_to_add)

                messages.success(request, "Hikayen başarıyla paylaşıldı! 🚀")
                return redirect("community-page")
            
            except Exception as e:
                # Beklenmedik bir hata olursa terminale yaz
                print(f"HATA OLUŞTU: {e}")
                messages.error(request, "Bir hata oluştu, lütfen tekrar dene.")
        else:
            # FORM GEÇERSİZSE NEDENİNİ TERMİNALE YAZ (Çok Önemli)
            print("FORM HATASI:", form.errors)
            messages.error(request, "Lütfen alanları kontrol et.")

    # --- GET İSTEĞİ (LİSTELEME) ---
    else:
        form = StoryForm()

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

@login_required
def story_detail(request, pk: int):
    story = get_object_or_404(Story.objects.prefetch_related("tags"), pk=pk, status=Story.Status.APPROVED)
    return render(request, "api/community_detail.html", {"story": story})

@require_POST
@login_required
def story_helpful(request, pk: int):
    story = get_object_or_404(Story, pk=pk)
    Story.objects.filter(pk=pk).update(helpful_count=F("helpful_count") + 1)
    return redirect(request.META.get('HTTP_REFERER', 'community-page'))