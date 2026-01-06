from django.db import models
from django.conf import settings
from django.utils.text import slugify

# DİKKAT: Buradan 'from .forms import ...' SATIRINI SİLDİK!

# --- MEVCUT MODELİN ---
class TherapySession(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    session_type = models.CharField(max_length=50)
    duration = models.IntegerField()
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.session_type} ({self.duration}s)"

# --- YENİ EKLENEN TOPLULUK MODELLERİ ---
class Tag(models.Model):
    name = models.CharField(max_length=50, verbose_name="Etiket Adı")
    slug = models.SlugField(unique=True, blank=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            safe_name = self.name.replace('ı', 'i').replace('İ', 'i')
            self.slug = slugify(safe_name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

class Story(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Beklemede'
        APPROVED = 'APPROVED', 'Onaylandı'
        REJECTED = 'REJECTED', 'Reddedildi'

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="stories")
    title = models.CharField(max_length=200, verbose_name="Başlık")
    body = models.TextField(verbose_name="Hikaye İçeriği")
    anon_id = models.CharField(max_length=50, verbose_name="Anonim Rumuz", blank=True) 
    helpful_count = models.PositiveIntegerField(default=0, verbose_name="Faydalı Bulma Sayısı")
    
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name="Durum"
    )
    
    tags = models.ManyToManyField(Tag, blank=True, related_name="stories", verbose_name="Etiketler")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.title} ({self.anon_id})"