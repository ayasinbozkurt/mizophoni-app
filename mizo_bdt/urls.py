from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from api.views import APIRootView, home_page

urlpatterns = [
    path('', home_page, name='home'),
    path('api/', APIRootView.as_view(), name='api-root'),
    path('admin/', admin.site.urls),
    path('users/', include('users.urls')),
    path('api/', include('api.urls')),
    path('api/diary/', include('diary.urls')),
    path('api/ai/', include('ai_service.urls')),
    path('api/cbt/', include('cbt.urls')),
    path('api/notifications/', include('notifications.urls')),
    path('api/analytics/', include('analytics.urls')),
    path('api/therapy/', include('therapy.urls')),
    path("community/", include("community.urls")),

]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

