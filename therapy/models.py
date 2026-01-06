from django.db import models
from django.conf import settings

class TherapyPlan(models.Model):
    """Hastaya özel terapi planı."""
    STATUS_CHOICES = [
        ('active', 'Aktif'),
        ('completed', 'Tamamlandı'),
        ('paused', 'Duraklatatıldı'),
        ('cancelled', 'İptal Edildi'),
    ]
    
    patient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='therapy_plans')
    therapist = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='managed_therapy_plans',
        limit_choices_to={'is_therapist': True},
        help_text="Sorumlu terapeut"
    )
    
    title = models.CharField(max_length=255, help_text="Terapi planının başlığı")
    description = models.TextField(help_text="Detaylı açıklama")
    
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    
    # Terapi türü ve hedefleri
    THERAPY_TYPES = [
        ('exposure', 'Maruz Bırakma Terapisi'),
        ('cognitive', 'Bilişsel Yeniden Yapılandırma'),
        ('behavioral', 'Davranışsal Müdahale'),
        ('mindfulness', 'Farkındalık Temelli'),
        ('combined', 'Kombinasyon'),
    ]
    
    therapy_type = models.CharField(max_length=50, choices=THERAPY_TYPES)
    goals = models.TextField(help_text="Terapi hedefleri")
    
    # Seans planlama
    sessions_per_week = models.IntegerField(default=1, help_text="Haftada kaç seans")
    total_planned_sessions = models.IntegerField(null=True, blank=True)
    completed_sessions = models.IntegerField(default=0)
    
    # Notlar
    therapist_notes = models.TextField(blank=True, null=True, help_text="Terapeut notları")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.patient.username} - {self.title}"
    
    @property
    def progress_percentage(self):
        if not self.total_planned_sessions:
            return 0
        return (self.completed_sessions / self.total_planned_sessions) * 100

class InterventionTechnique(models.Model):
    """Müdahale teknikleri."""
    therapy_plan = models.ForeignKey(TherapyPlan, on_delete=models.CASCADE, related_name='intervention_techniques')
    
    name = models.CharField(max_length=255, help_text="Teknik adı")
    description = models.TextField(help_text="Teknik açıklaması")
    
    week_introduced = models.IntegerField(help_text="Kaçıncı haftada tanıtıldı")
    
    # Uygulama sıklığı
    frequency = models.CharField(max_length=100, help_text="Uygulama sıklığı (günde 1x, haftada 3x vb.)")
    
    # Hazır mı, devam mı, bitti mi?
    STATUS_CHOICES = [
        ('pending', 'Bekleniyor'),
        ('in_progress', 'Devam Ediyor'),
        ('completed', 'Tamamlandı'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # Efektivite
    effectiveness_score = models.IntegerField(
        null=True, blank=True,
        choices=[(i, i) for i in range(1, 11)],
        help_text="1-10 arası efektivite skoru"
    )
    
    notes = models.TextField(blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['week_introduced']
    
    def __str__(self):
        return f"{self.name} - {self.therapy_plan}"

class TherapistNote(models.Model):
    """Terapeut notları (her seans sonrası)."""
    therapy_plan = models.ForeignKey(TherapyPlan, on_delete=models.CASCADE, related_name='session_notes')
    patient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='therapist_notes_received')
    therapist = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='therapist_notes_written'
    )
    
    session_date = models.DateField()
    
    # Seans notları
    topics_discussed = models.TextField(help_text="Görüşülen konular")
    patient_feedback = models.TextField(blank=True, null=True, help_text="Hastanın geri bildirimi")
    homework_assigned = models.TextField(blank=True, null=True, help_text="Verilen ödev")
    homework_completion_notes = models.TextField(blank=True, null=True, help_text="Ödev tamamlama notları")
    
    # İlerleme değerlendirmesi
    PROGRESS_CHOICES = [
        ('excellent', 'Çok İyi'),
        ('good', 'İyi'),
        ('moderate', 'Orta'),
        ('poor', 'Kötü'),
    ]
    session_progress = models.CharField(max_length=20, choices=PROGRESS_CHOICES, help_text="Seans ilerlemesi")
    
    # Sonraki seans planı
    next_session_focus = models.TextField(blank=True, null=True, help_text="Sonraki seansın odak noktası")
    recommendations = models.TextField(blank=True, null=True, help_text="Öneriler")
    
    # Seans duygusu
    session_duration_minutes = models.IntegerField(help_text="Seans süresi (dakika)")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-session_date']
        unique_together = ('therapy_plan', 'session_date')
    
    def __str__(self):
        return f"{self.therapy_plan} - Seans Notu ({self.session_date})"

class PatientAssignment(models.Model):
    """Hastanın terapeute atanması."""
    STATUS_CHOICES = [
        ('active', 'Aktif'),
        ('inactive', 'İnaktif'),
        ('transferred', 'Başka Terapeute Gönderildi'),
    ]
    
    patient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='therapist_assignments')
    therapist = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='assigned_patients',
        limit_choices_to={'is_therapist': True}
    )
    
    assigned_date = models.DateField(auto_now_add=True)
    unassigned_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    
    # İletişim tercihleri
    preferred_communication = models.CharField(
        max_length=50,
        choices=[
            ('in_person', 'Yüz Yüze'),
            ('online', 'Çevrimiçi'),
            ('phone', 'Telefon'),
            ('flexible', 'Esnek'),
        ],
        default='flexible'
    )
    
    notes = models.TextField(blank=True, null=True)
    
    class Meta:
        ordering = ['-assigned_date']
        unique_together = ('patient', 'therapist')
    
    def __str__(self):
        return f"{self.patient.username} -> {self.therapist.username}"
