from django.db import models
from django.conf import settings

class Trigger(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    timestamp = models.DateTimeField(auto_now_add=True)
    sound_source = models.CharField(max_length=255)
    intensity = models.IntegerField(choices=[(i, i) for i in range(1, 11)])
    emotional_response = models.TextField()
    context = models.TextField(blank=True, null=True)
    
    class Meta:
        ordering = ['-timestamp']
    
    def __str__(self):
        return f"{self.user.username} - {self.sound_source} ({self.timestamp})"

class CopingStrategy(models.Model):
    trigger = models.ForeignKey(Trigger, related_name='strategies', on_delete=models.CASCADE)
    strategy_name = models.CharField(max_length=255)
    effectiveness = models.IntegerField(choices=[(i, i) for i in range(1, 11)])
    notes = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.strategy_name} for {self.trigger.sound_source}"

class MoodEntry(models.Model):
    """Kullanıcının günlük ruh halini takip eden model."""
    MOOD_CHOICES = [
        (1, 'Çok Kötü'),
        (2, 'Kötü'),
        (3, 'Normal'),
        (4, 'İyi'),
        (5, 'Çok İyi'),
    ]
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='mood_entries')
    date = models.DateField(auto_now_add=True)
    mood_score = models.IntegerField(choices=MOOD_CHOICES)
    anxiety_level = models.IntegerField(choices=[(i, i) for i in range(1, 11)], help_text="1-10 arası kaygı seviyesi")
    stress_level = models.IntegerField(choices=[(i, i) for i in range(1, 11)], help_text="1-10 arası stres seviyesi")
    notes = models.TextField(blank=True, null=True, help_text="Günün detaylı notları")
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-date']
        unique_together = ('user', 'date')
    
    def __str__(self):
        return f"{self.user.username} - Ruh Hali: {self.mood_score} ({self.date})"

class SymptomHistory(models.Model):
    """Mizofoni semptomlarının tarihsel kaydı."""
    SEVERITY_CHOICES = [
        (1, 'Hafif'),
        (2, 'Orta'),
        (3, 'Şiddetli'),
        (4, 'Çok Şiddetli'),
    ]
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='symptom_history')
    date = models.DateField(auto_now_add=True)
    symptom_description = models.TextField(help_text="Yaşanan semptom tanımı")
    severity = models.IntegerField(choices=SEVERITY_CHOICES)
    triggered_by = models.ForeignKey(Trigger, on_delete=models.SET_NULL, null=True, blank=True, related_name='symptoms')
    used_strategy = models.CharField(max_length=255, blank=True, null=True)
    strategy_effectiveness = models.IntegerField(choices=[(i, i) for i in range(1, 11)], null=True, blank=True)
    notes = models.TextField(blank=True, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-date']
    
    def __str__(self):
        return f"{self.user.username} - {self.severity}. Semptom ({self.date})"

class TherapySession(models.Model):
    """Terapi seansı bilgileri ve ilerlemesi."""
    SESSION_TYPE_CHOICES = [
        ('exposure', 'Maruz Bırakma Terapisi'),
        ('cognitive', 'Bilişsel Yeniden Yapılandırma'),
        ('relaxation', 'Rahatlama Teknikleri'),
        ('coping', 'Başa Çıkma Stratejileri'),
        ('other', 'Diğer'),
    ]
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='therapy_sessions')
    date = models.DateField(auto_now_add=True)
    session_type = models.CharField(max_length=50, choices=SESSION_TYPE_CHOICES)
    duration_minutes = models.IntegerField(help_text="Seans süresi (dakika)")
    notes = models.TextField(help_text="Seans notları")
    assigned_exercise = models.CharField(max_length=255, blank=True, null=True)
    homework_completed = models.BooleanField(default=False)
    homework_notes = models.TextField(blank=True, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-date']
    
    def __str__(self):
        return f"{self.user.username} - {self.session_type} Seansı ({self.date})"
