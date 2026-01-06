from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import TriggerViewSet, CopingStrategyViewSet, MoodEntryViewSet, SymptomHistoryViewSet, TherapySessionViewSet

router = DefaultRouter()
router.register(r'triggers', TriggerViewSet, basename='trigger')
router.register(r'strategies', CopingStrategyViewSet, basename='strategy')
router.register(r'moods', MoodEntryViewSet, basename='mood')
router.register(r'symptoms', SymptomHistoryViewSet, basename='symptom')
router.register(r'sessions', TherapySessionViewSet, basename='session')

urlpatterns = [
    path('', include(router.urls)),
]
