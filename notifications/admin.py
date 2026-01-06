from django.contrib import admin
from .models import Notification, NotificationPreference, DailyCheckin

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'notification_type', 'title', 'is_read', 'created_at')
    list_filter = ('is_read', 'notification_type', 'created_at')
    search_fields = ('user__username', 'title', 'message')

@admin.register(NotificationPreference)
class NotificationPreferenceAdmin(admin.ModelAdmin):
    list_display = ('user', 'daily_checkin_enabled', 'exercise_reminder_enabled', 'progress_update_enabled')
    search_fields = ('user__username',)

@admin.register(DailyCheckin)
class DailyCheckinAdmin(admin.ModelAdmin):
    list_display = ('user', 'date', 'completed', 'mood_score')
    list_filter = ('completed', 'date')
    search_fields = ('user__username',)
