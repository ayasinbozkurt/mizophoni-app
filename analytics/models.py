from django.db import models
from django.conf import settings
from django.db.models import Avg, Count, Q
from datetime import timedelta
from django.utils.timezone import now

class ProgressReport(models.Model):
    """Kullanıcının ilerlemesini özetleyen rapor."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='progress_reports')
    report_date = models.DateField(auto_now_add=True)
    period = models.CharField(max_length=20, choices=[('weekly', 'Haftalık'), ('monthly', 'Aylık')])
    
    # Tetikleyici istatistikleri
    total_triggers = models.IntegerField(default=0)
    avg_trigger_intensity = models.FloatField(default=0)
    top_trigger = models.CharField(max_length=255, blank=True, null=True)
    
    # Strateji etkinliği
    avg_strategy_effectiveness = models.FloatField(default=0)
    most_effective_strategy = models.CharField(max_length=255, blank=True, null=True)
    
    # Ruh hali ve semptomu
    avg_mood_score = models.FloatField(default=0)
    avg_symptom_severity = models.FloatField(default=0)
    
    # Terapi ilişkili
    therapy_sessions_completed = models.IntegerField(default=0)
    cbt_exercises_completed = models.IntegerField(default=0)
    compliance_rate = models.FloatField(default=0)  # Yüzde
    
    summary = models.TextField(blank=True, null=True, help_text="İnsan tarafından okunabilir özet")
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-report_date']
    
    def __str__(self):
        return f"{self.user.username} - {self.period} Rapor ({self.report_date})"

class TriggerPattern(models.Model):
    """Tetikleyici desenlerini analiz et."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='trigger_patterns')
    sound_source = models.CharField(max_length=255)
    
    # İstatistikler
    occurrence_count = models.IntegerField(default=1)
    avg_intensity = models.FloatField(default=0)
    avg_emotional_response_length = models.IntegerField(default=0)
    most_common_time = models.CharField(max_length=50, blank=True, null=True, help_text="En sık ortaya çıkan zaman")
    
    # En etkili strateji
    most_effective_strategy = models.CharField(max_length=255, blank=True, null=True)
    strategy_effectiveness_rate = models.FloatField(default=0)
    
    last_updated = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ('user', 'sound_source')
        ordering = ['-occurrence_count']
    
    def __str__(self):
        return f"{self.user.username} - {self.sound_source}"

class MoodTrend(models.Model):
    """Ruh hali trendleri."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='mood_trends')
    date = models.DateField()
    
    avg_mood_score = models.FloatField()
    avg_anxiety = models.FloatField()
    avg_stress = models.FloatField()
    
    data_point_count = models.IntegerField(default=0)
    
    trend_direction = models.CharField(max_length=20, choices=[
        ('improving', 'İyileşiyor'),
        ('declining', 'Kötüleşiyor'),
        ('stable', 'Sabit')
    ], default='stable')
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('user', 'date')
        ordering = ['-date']
    
    def __str__(self):
        return f"{self.user.username} - Ruh Hali Trend ({self.date})"

class AchievementBadge(models.Model):
    """Kullanıcı başarıları ve rozetleri."""
    BADGE_TYPES = [
        ('checkin_streak', 'Check-in Serisi'),
        ('trigger_management', 'Tetikleyici Yönetimi'),
        ('therapy_commitment', 'Terapi Taahhüdü'),
        ('progress_milestone', 'İlerleme Dönüm Noktası'),
        ('perfect_week', 'Mükemmel Hafta'),
        ('strategy_master', 'Strateji Ustası'),
    ]
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='achievement_badges')
    badge_type = models.CharField(max_length=50, choices=BADGE_TYPES)
    title = models.CharField(max_length=255)
    description = models.TextField()
    earned_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-earned_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.title}"
