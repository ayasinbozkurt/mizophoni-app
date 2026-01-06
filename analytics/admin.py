from django.contrib import admin
from .models import ProgressReport, TriggerPattern, MoodTrend, AchievementBadge

@admin.register(ProgressReport)
class ProgressReportAdmin(admin.ModelAdmin):
    list_display = ('user', 'period', 'report_date', 'avg_mood_score', 'compliance_rate')
    list_filter = ('period', 'report_date')
    search_fields = ('user__username',)

@admin.register(TriggerPattern)
class TriggerPatternAdmin(admin.ModelAdmin):
    list_display = ('user', 'sound_source', 'occurrence_count', 'avg_intensity', 'most_effective_strategy')
    search_fields = ('user__username', 'sound_source')

@admin.register(MoodTrend)
class MoodTrendAdmin(admin.ModelAdmin):
    list_display = ('user', 'date', 'avg_mood_score', 'trend_direction')
    list_filter = ('trend_direction', 'date')
    search_fields = ('user__username',)

@admin.register(AchievementBadge)
class AchievementBadgeAdmin(admin.ModelAdmin):
    list_display = ('user', 'badge_type', 'title', 'earned_at')
    list_filter = ('badge_type', 'earned_at')
    search_fields = ('user__username', 'title')
