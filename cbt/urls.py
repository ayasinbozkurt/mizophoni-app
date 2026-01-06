from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import CBTModuleViewSet, UserCBTProgressViewSet, AutomaticThoughtRecordViewSet

router = DefaultRouter()
router.register(r'modules', CBTModuleViewSet, basename='cbt-module')
router.register(r'progress', UserCBTProgressViewSet, basename='cbt-progress')
router.register(r'automatic-thought-records', AutomaticThoughtRecordViewSet, basename='automatic-thought-record')

urlpatterns = [
    path('', include(router.urls)),
]
