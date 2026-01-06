from django.urls import path
# Yeni eklenen community view'larını da buraya ekledim (community_page, story_detail, story_helpful)
from .views import (
    TriggerStatsView, home_page, diary_page, exercises_page, stats_page, 
    ai_chat_page, exercise_detail, test_view, bdt_guide_page, 
    bdt_landing_page, exposure_therapy_page, exercise_stats_page, 
    sound_blending_page, complete_session,
    community_page, story_detail, story_helpful
)

urlpatterns = [
    path('stats-data/', TriggerStatsView.as_view(), name='trigger-stats'),
    path('stats/exercise/<int:exercise_id>/', exercise_stats_page, name='exercise-stats-page'),
    path('diary/', diary_page, name='diary-page'),
    path('exercises/', exercises_page, name='exercises-page'),
    path('stats/', stats_page, name='stats-page'),
    path('ai-chat/', ai_chat_page, name='ai-chat-page'),
    path('bdt/', bdt_landing_page, name='bdt-landing-page'),
    path('bdt-guide/', bdt_guide_page, name='bdt-guide-page'),
    path('exposure-therapy/', exposure_therapy_page, name='exposure-therapy-page'),
    path('exercise/<int:exercise_id>/', exercise_detail, name='exercise-detail'),
    path('test-view/', test_view, name='test-view'),
    path('sound-blending/', sound_blending_page, name='sound-blending-page'),
    path('complete-session/', complete_session, name='complete-session'),
    
    # Düzeltilmiş Community Yolları (views. ifadesi kaldırıldı)
    path('community/', community_page, name='community-page'),
    path('community/<int:pk>/', story_detail, name='story-detail'),
    path('community/<int:pk>/helpful/', story_helpful, name='story-helpful'),
]