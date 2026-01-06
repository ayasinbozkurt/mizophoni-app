from rest_framework import serializers
from .models import Trigger, CopingStrategy, MoodEntry, SymptomHistory, TherapySession

class CopingStrategySerializer(serializers.ModelSerializer):
    class Meta:
        model = CopingStrategy
        fields = '__all__'

class TriggerSerializer(serializers.ModelSerializer):
    strategies = CopingStrategySerializer(many=True, read_only=True)
    
    class Meta:
        model = Trigger
        fields = '__all__'
        read_only_fields = ('user', 'timestamp')

class MoodEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = MoodEntry
        fields = '__all__'
        read_only_fields = ('user', 'timestamp')

class SymptomHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = SymptomHistory
        fields = '__all__'
        read_only_fields = ('user', 'timestamp')

class TherapySessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = TherapySession
        fields = '__all__'
        read_only_fields = ('user', 'timestamp')
