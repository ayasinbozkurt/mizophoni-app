from django.db import models
from django.contrib.auth.models import User
from django.conf import settings

class CBTModule(models.Model):
    title = models.CharField(max_length=255)
    description = models.TextField()
    order = models.IntegerField(default=0)
    
    def __str__(self):
        return self.title

class CBTExercise(models.Model):
    module = models.ForeignKey(CBTModule, related_name='exercises', on_delete=models.CASCADE)
    title = models.CharField(max_length=255)
    content = models.TextField() # Instructions or educational text
    exercise_type = models.CharField(max_length=50, choices=[
        ('text', 'Text Entry'),
        ('choice', 'Multiple Choice'),
        ('rating', 'Rating Scale')
    ])
    
    def __str__(self):
        return f"{self.module.title} - {self.title}"

class UserCBTProgress(models.Model):
    user = models.ForeignKey('users.User', on_delete=models.CASCADE)
    exercise = models.ForeignKey(CBTExercise, on_delete=models.CASCADE)
    completed = models.BooleanField(default=False)
    response = models.TextField(blank=True, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.exercise.title}"

class AutomaticThoughtRecord(models.Model):
    """Otomatik Düşünce Kaydı - BDT Modülü"""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='thought_records')
    
    # Step 1: Event
    trigger_event = models.TextField(help_text="Tetiklenme olayının açıklaması")
    event_time = models.TimeField(blank=True, null=True)
    event_location = models.CharField(max_length=255, blank=True)
    
    # Step 2: Trigger
    sound_source = models.CharField(max_length=100, help_text="Ses türü")
    intensity_score = models.IntegerField(choices=[(i, f"{i}/10") for i in range(1, 11)])
    
    # Step 3: Emotions
    emotions = models.JSONField(default=list, help_text="Seçilen duygular listesi")
    physical_response = models.TextField(blank=True, help_text="Bedensel tepkiler")
    emotion_intensity = models.IntegerField(choices=[(i, f"{i}/10") for i in range(1, 11)])
    
    # Step 4: Automatic Thought
    automatic_thought = models.TextField(help_text="Otomatik düşünce")
    
    # Step 5: Cognitive Distortion
    cognitive_distortion = models.CharField(
        max_length=100,
        blank=True,
        choices=[
            ('felaketlestirme', 'Felaketleştirme'),
            ('kisiselestirme', 'Kişiselleştirme'),
            ('zihin_okuma', 'Zihin Okuma'),
            ('ya_hep_ya_hic', 'Ya Hep Ya Hiç'),
            ('genellestirme', 'Genelleştirme'),
            ('buyutme_kucultus', 'Büyütme/Küçültüş'),
        ]
    )
    distortion_explanation = models.TextField(blank=True)
    
    # Step 6: Alternative Thought
    alternative_thought = models.TextField(blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.sound_source} ({self.created_at.strftime('%Y-%m-%d %H:%M')})"
