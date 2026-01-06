from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.utils.timezone import now
from datetime import timedelta
from .models import Trigger, CopingStrategy, MoodEntry, SymptomHistory, TherapySession
from .serializers import TriggerSerializer, CopingStrategySerializer, MoodEntrySerializer, SymptomHistorySerializer, TherapySessionSerializer

class TriggerViewSet(viewsets.ModelViewSet):
    serializer_class = TriggerSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Trigger.objects.filter(user=self.request.user).order_by('-timestamp')

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
    
    @action(detail=False, methods=['get'])
    def latest(self, request):
        """En son 10 tetikleyiciyi getir."""
        triggers = self.get_queryset()[:10]
        serializer = self.get_serializer(triggers, many=True)
        return Response(serializer.data)

class CopingStrategyViewSet(viewsets.ModelViewSet):
    serializer_class = CopingStrategySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return CopingStrategy.objects.filter(trigger__user=self.request.user)

class MoodEntryViewSet(viewsets.ModelViewSet):
    """Günlük ruh hali kaydı viewset."""
    serializer_class = MoodEntrySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return MoodEntry.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
    
    @action(detail=False, methods=['get'])
    def weekly_average(self, request):
        """Haftalık ortalama ruh hali ve kaygı/stres seviyesi."""
        seven_days_ago = now().date() - timedelta(days=7)
        moods = MoodEntry.objects.filter(user=request.user, date__gte=seven_days_ago)
        
        if not moods.exists():
            return Response({"message": "Yeterli veri yok"}, status=status.HTTP_404_NOT_FOUND)
        
        avg_mood = sum([m.mood_score for m in moods]) / len(moods)
        avg_anxiety = sum([m.anxiety_level for m in moods]) / len(moods)
        avg_stress = sum([m.stress_level for m in moods]) / len(moods)
        
        return Response({
            "average_mood": round(avg_mood, 2),
            "average_anxiety": round(avg_anxiety, 2),
            "average_stress": round(avg_stress, 2),
            "data_points": len(moods)
        })

class SymptomHistoryViewSet(viewsets.ModelViewSet):
    """Semptom tarihi viewset."""
    serializer_class = SymptomHistorySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return SymptomHistory.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
    
    @action(detail=False, methods=['get'])
    def severity_trends(self, request):
        """Semptom şiddetinin zaman içindeki trendini göster."""
        seven_days_ago = now().date() - timedelta(days=7)
        symptoms = SymptomHistory.objects.filter(user=request.user, date__gte=seven_days_ago).order_by('date')
        
        trends = []
        for symptom in symptoms:
            trends.append({
                "date": symptom.date,
                "severity": symptom.severity,
                "description": symptom.symptom_description
            })
        
        return Response({"severity_trends": trends})

class TherapySessionViewSet(viewsets.ModelViewSet):
    """Terapi seansı viewset."""
    serializer_class = TherapySessionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return TherapySession.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
    
    @action(detail=False, methods=['get'])
    def compliance_rate(self, request):
        """Terapi uyum oranını hesapla (ödev tamamlama)."""
        sessions = TherapySession.objects.filter(user=request.user)
        
        if not sessions.exists():
            return Response({"message": "Seans verisi yok"}, status=status.HTTP_404_NOT_FOUND)
        
        completed = sessions.filter(homework_completed=True).count()
        total = sessions.count()
        compliance_percentage = (completed / total) * 100
        
        return Response({
            "completed_homework": completed,
            "total_sessions": total,
            "compliance_rate": round(compliance_percentage, 2)
        })
