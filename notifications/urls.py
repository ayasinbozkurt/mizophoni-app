from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import NotificationViewSet, NotificationPreferenceViewSet, DailyCheckinViewSet

router = DefaultRouter()
router.register(r'', NotificationViewSet, basename='notification')
router.register(r'checkins', DailyCheckinViewSet, basename='daily-checkin')

urlpatterns = [
    path('', include(router.urls)),
    path('preferences/', NotificationPreferenceViewSet.as_view({'get': 'list', 'put': 'update'}), name='notification-preferences'),
]
