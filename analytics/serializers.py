from rest_framework import serializers
from .models import ProgressReport, TriggerPattern, MoodTrend, AchievementBadge

class ProgressReportSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProgressReport
        fields = '__all__'

class TriggerPatternSerializer(serializers.ModelSerializer):
    class Meta:
        model = TriggerPattern
        fields = '__all__'

class MoodTrendSerializer(serializers.ModelSerializer):
    class Meta:
        model = MoodTrend
        fields = '__all__'

class AchievementBadgeSerializer(serializers.ModelSerializer):
    class Meta:
        model = AchievementBadge
        fields = '__all__'
