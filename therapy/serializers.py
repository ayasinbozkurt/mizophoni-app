from rest_framework import serializers
from .models import TherapyPlan, InterventionTechnique, TherapistNote, PatientAssignment

class InterventionTechniqueSerializer(serializers.ModelSerializer):
    class Meta:
        model = InterventionTechnique
        fields = '__all__'

class TherapyPlanSerializer(serializers.ModelSerializer):
    intervention_techniques = InterventionTechniqueSerializer(many=True, read_only=True)
    
    class Meta:
        model = TherapyPlan
        fields = '__all__'
        read_only_fields = ('patient', 'created_at', 'updated_at')

class TherapistNoteSerializer(serializers.ModelSerializer):
    class Meta:
        model = TherapistNote
        fields = '__all__'
        read_only_fields = ('therapist', 'created_at', 'updated_at')

class PatientAssignmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = PatientAssignment
        fields = '__all__'
