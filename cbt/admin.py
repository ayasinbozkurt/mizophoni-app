from django.contrib import admin
from .models import CBTModule, CBTExercise, UserCBTProgress, AutomaticThoughtRecord

@admin.register(CBTModule)
class CBTModuleAdmin(admin.ModelAdmin):
    list_display = ['title', 'order']
    ordering = ['order']

@admin.register(CBTExercise)
class CBTExerciseAdmin(admin.ModelAdmin):
    list_display = ['title', 'module', 'exercise_type']
    list_filter = ['module', 'exercise_type']
    search_fields = ['title', 'content']

@admin.register(UserCBTProgress)
class UserCBTProgressAdmin(admin.ModelAdmin):
    list_display = ['user', 'exercise', 'completed', 'timestamp']
    list_filter = ['completed', 'timestamp']
    search_fields = ['user__username', 'exercise__title']

@admin.register(AutomaticThoughtRecord)
class AutomaticThoughtRecordAdmin(admin.ModelAdmin):
    list_display = ['user', 'sound_source', 'intensity_score', 'cognitive_distortion', 'created_at']
    list_filter = ['sound_source', 'intensity_score', 'cognitive_distortion', 'created_at']
    search_fields = ['user__username', 'trigger_event', 'automatic_thought']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = (
        ('Kullanıcı Bilgisi', {
            'fields': ('user',)
        }),
        ('Adım 1: Olay', {
            'fields': ('trigger_event', 'event_time', 'event_location')
        }),
        ('Adım 2: Tetikleyici', {
            'fields': ('sound_source', 'intensity_score')
        }),
        ('Adım 3: Duygular', {
            'fields': ('emotions', 'physical_response', 'emotion_intensity')
        }),
        ('Adım 4: Otomatik Düşünce', {
            'fields': ('automatic_thought',)
        }),
        ('Adım 5: Bilişsel Çarpıtma', {
            'fields': ('cognitive_distortion', 'distortion_explanation')
        }),
        ('Adım 6: Alternatif Düşünce', {
            'fields': ('alternative_thought',)
        }),
        ('Metadata', {
            'fields': ('completed', 'created_at', 'updated_at')
        }),
    )

