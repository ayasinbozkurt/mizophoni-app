from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import TherapyPlanViewSet, InterventionTechniqueViewSet, TherapistNoteViewSet, PatientAssignmentViewSet

router = DefaultRouter()
router.register(r'plans', TherapyPlanViewSet, basename='therapy-plan')
router.register(r'techniques', InterventionTechniqueViewSet, basename='intervention-technique')
router.register(r'notes', TherapistNoteViewSet, basename='therapist-note')
router.register(r'assignments', PatientAssignmentViewSet, basename='patient-assignment')

urlpatterns = [
    path('', include(router.urls)),
]
