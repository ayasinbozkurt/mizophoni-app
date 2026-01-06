from django.urls import path
from .views import community_page, story_detail, story_helpful

urlpatterns = [
    path("", community_page, name="community-page"),
    path("<int:pk>/", story_detail, name="story-detail"),
    path("<int:pk>/helpful/", story_helpful, name="story-helpful"),
]
