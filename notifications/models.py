from django.db import models
from django.conf import settings

class Notification(models.Model):
    """Kullanıcılara gönderilen bildirimler."""
    NOTIFICATION_TYPES = [
        ('daily_checkin', 'Günlük Check-in'),
        ('exercise_reminder', 'Egzersiz Hatırlatması'),
        ('progress_update', 'İlerleme Güncellemesi'),
        ('therapy_session', 'Terapi Seansı Hatırlatması'),
        ('ai_suggestion', 'AI Önerisi'),
        ('achievement', 'Başarı Ödülü'),
    ]
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=50, choices=NOTIFICATION_TYPES)
    title = models.CharField(max_length=255)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    scheduled_for = models.DateTimeField(null=True, blank=True, help_text="Planlanan gönderim zamanı")
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.title}"

class NotificationPreference(models.Model):
    """Kullanıcı bildirim tercihler."""
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notification_preference')
    daily_checkin_enabled = models.BooleanField(default=True, help_text="Günlük check-in hatırlatmaları")
    exercise_reminder_enabled = models.BooleanField(default=True, help_text="Egzersiz hatırlatmaları")
    progress_update_enabled = models.BooleanField(default=True, help_text="İlerleme güncellemeleri")
    therapy_session_reminder_enabled = models.BooleanField(default=True, help_text="Terapi seansı hatırlatmaları")
    ai_suggestion_enabled = models.BooleanField(default=True, help_text="AI önerileri")
    daily_checkin_time = models.TimeField(default='09:00', help_text="Günlük check-in saati")
    reminder_frequency_days = models.IntegerField(default=7, help_text="Egzersiz hatırlatması sıklığı (gün)")
    
    def __str__(self):
        return f"{self.user.username}'ın Bildirim Tercihleri"

class DailyCheckin(models.Model):
    """Günlük check-in sistemi."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='daily_checkins')
    date = models.DateField(auto_now_add=True)
    completed = models.BooleanField(default=False)
    mood_score = models.IntegerField(null=True, blank=True, choices=[(i, i) for i in range(1, 6)])
    main_trigger = models.CharField(max_length=255, null=True, blank=True)
    notes = models.TextField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-date']
        unique_together = ('user', 'date')
    
    def __str__(self):
        return f"{self.user.username} - {self.date}"
