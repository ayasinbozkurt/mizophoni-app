from rest_framework import serializers
from .models import CBTModule, CBTExercise, UserCBTProgress, AutomaticThoughtRecord

class CBTExerciseSerializer(serializers.ModelSerializer):
    class Meta:
        model = CBTExercise
        fields = '__all__'

class CBTModuleSerializer(serializers.ModelSerializer):
    exercises = CBTExerciseSerializer(many=True, read_only=True)
    
    class Meta:
        model = CBTModule
        fields = '__all__'

class UserCBTProgressSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserCBTProgress
        fields = '__all__'

class AutomaticThoughtRecordSerializer(serializers.ModelSerializer):
    user_username = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = AutomaticThoughtRecord
        fields = [
            'id',
            'user',
            'user_username',
            'trigger_event',
            'event_time',
            'event_location',
            'sound_source',
            'intensity_score',
            'emotions',
            'physical_response',
            'emotion_intensity',
            'automatic_thought',
            'cognitive_distortion',
            'distortion_explanation',
            'alternative_thought',
            'created_at',
            'updated_at',
            'completed'
        ]
        read_only_fields = ['id', 'user', 'user_username', 'created_at', 'updated_at']
