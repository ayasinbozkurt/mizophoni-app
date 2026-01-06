from django.contrib import admin
from .models import TherapyPlan, InterventionTechnique, TherapistNote, PatientAssignment

@admin.register(TherapyPlan)
class TherapyPlanAdmin(admin.ModelAdmin):
    list_display = ('patient', 'therapist', 'therapy_type', 'status', 'start_date')
    list_filter = ('status', 'therapy_type', 'start_date')
    search_fields = ('patient__username', 'therapist__username', 'title')

@admin.register(InterventionTechnique)
class InterventionTechniqueAdmin(admin.ModelAdmin):
    list_display = ('name', 'therapy_plan', 'status', 'week_introduced', 'effectiveness_score')
    list_filter = ('status', 'week_introduced')
    search_fields = ('name', 'therapy_plan__patient__username')

@admin.register(TherapistNote)
class TherapistNoteAdmin(admin.ModelAdmin):
    list_display = ('therapy_plan', 'session_date', 'session_progress', 'session_duration_minutes')
    list_filter = ('session_progress', 'session_date')
    search_fields = ('therapy_plan__patient__username', 'therapist__username')

@admin.register(PatientAssignment)
class PatientAssignmentAdmin(admin.ModelAdmin):
    list_display = ('patient', 'therapist', 'status', 'assigned_date')
    list_filter = ('status', 'assigned_date')
    search_fields = ('patient__username', 'therapist__username')
