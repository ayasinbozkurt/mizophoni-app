from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ProgressReportViewSet, TriggerPatternViewSet, MoodTrendViewSet, AchievementBadgeViewSet

router = DefaultRouter()
router.register(r'reports', ProgressReportViewSet, basename='progress-report')
router.register(r'patterns', TriggerPatternViewSet, basename='trigger-pattern')
router.register(r'moods', MoodTrendViewSet, basename='mood-trend')
router.register(r'badges', AchievementBadgeViewSet, basename='achievement-badge')

urlpatterns = [
    path('', include(router.urls)),
]
