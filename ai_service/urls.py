from django.urls import path
from .views import AISuggestionView, AIChatView, PersonalizedRecommendationsView, ProgressAnalysisView, CBTGuideView, ExposureTherapySessionView

urlpatterns = [
    path('suggest/', AISuggestionView.as_view(), name='ai-suggest'),
    path('chat/', AIChatView.as_view(), name='ai-chat'),
    path('cbt-guide/', CBTGuideView.as_view(), name='cbt-guide'),
    path('recommendations/', PersonalizedRecommendationsView.as_view(), name='ai-recommendations'),
    path('progress-analysis/', ProgressAnalysisView.as_view(), name='ai-progress-analysis'),
    path('exposure-sessions/', ExposureTherapySessionView.as_view(), name='exposure-sessions'),
]
