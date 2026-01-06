from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.utils.timezone import now
from django.db.models import Avg, Count, Q, F
from datetime import timedelta
from diary.models import Trigger, CopingStrategy, MoodEntry, SymptomHistory
from cbt.models import UserCBTProgress
from .models import ProgressReport, TriggerPattern, MoodTrend, AchievementBadge
from .serializers import ProgressReportSerializer, TriggerPatternSerializer, MoodTrendSerializer, AchievementBadgeSerializer

class ProgressReportViewSet(viewsets.ReadOnlyModelViewSet):
    """İlerleme raporlarını görüntüle."""
    serializer_class = ProgressReportSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return ProgressReport.objects.filter(user=self.request.user)

    @action(detail=False, methods=['post'])
    def generate_weekly_report(self, request):
        """Haftalık rapor oluştur."""
        user = request.user
        seven_days_ago = now().date() - timedelta(days=7)
        
        # Tetikleyici istatistikleri
        triggers = Trigger.objects.filter(user=user, timestamp__gte=seven_days_ago)
        total_triggers = triggers.count()
        avg_intensity = triggers.aggregate(Avg('intensity'))['intensity__avg'] or 0
        
        # En sık tetikleyici
        top_trigger = triggers.values('sound_source').annotate(count=Count('id')).order_by('-count').first()
        top_trigger_name = top_trigger['sound_source'] if top_trigger else None
        
        # Strateji etkinliği
        strategies = CopingStrategy.objects.filter(
            trigger__user=user, trigger__timestamp__gte=seven_days_ago
        )
        avg_effectiveness = strategies.aggregate(Avg('effectiveness'))['effectiveness__avg'] or 0
        
        # Ruh hali
        mood_entries = MoodEntry.objects.filter(user=user, date__gte=seven_days_ago)
        avg_mood = mood_entries.aggregate(Avg('mood_score'))['mood_score__avg'] or 0
        
        # Semptom şiddeti
        symptoms = SymptomHistory.objects.filter(user=user, date__gte=seven_days_ago)
        avg_severity = symptoms.aggregate(Avg('severity'))['severity__avg'] or 0
        
        # Terapi uyumu
        therapy_sessions = UserCBTProgress.objects.filter(
            user=user, timestamp__gte=seven_days_ago, completed=True
        ).count()
        
        report = ProgressReport.objects.create(
            user=user,
            period='weekly',
            total_triggers=total_triggers,
            avg_trigger_intensity=round(avg_intensity, 2),
            top_trigger=top_trigger_name,
            avg_strategy_effectiveness=round(avg_effectiveness, 2),
            avg_mood_score=round(avg_mood, 2),
            avg_symptom_severity=round(avg_severity, 2),
            cbt_exercises_completed=therapy_sessions,
            compliance_rate=(therapy_sessions / 7 * 100) if total_triggers > 0 else 0,
            summary=f"Bu haftanız {total_triggers} tetikleyici olayı vardı. Ortalama yoğunluk: {avg_intensity:.1f}/10. "
                   f"Ruh haliniz ortalama {avg_mood:.1f}/5 oldu. {therapy_sessions} adet BDT egzersizi tamamladınız."
        )
        
        serializer = self.get_serializer(report)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

class TriggerPatternViewSet(viewsets.ReadOnlyModelViewSet):
    """Tetikleyici desenlerini analiz et."""
    serializer_class = TriggerPatternSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return TriggerPattern.objects.filter(user=self.request.user).order_by('-occurrence_count')

    @action(detail=False, methods=['get'])
    def update_patterns(self, request):
        """Tetikleyici desenlerini yenile/güncelle."""
        user = request.user
        
        # Tüm tetikleyicileri analiz et
        all_triggers = Trigger.objects.filter(user=user)
        
        for sound_source in all_triggers.values_list('sound_source', flat=True).distinct():
            sound_triggers = all_triggers.filter(sound_source=sound_source)
            
            # İstatistikleri hesapla
            occurrence_count = sound_triggers.count()
            avg_intensity = sound_triggers.aggregate(Avg('intensity'))['intensity__avg']
            
            # En etkili strateji
            strategies = CopingStrategy.objects.filter(
                trigger__in=sound_triggers
            ).values('strategy_name').annotate(
                avg_eff=Avg('effectiveness')
            ).order_by('-avg_eff').first()
            
            pattern, created = TriggerPattern.objects.get_or_create(
                user=user,
                sound_source=sound_source,
                defaults={'occurrence_count': 0}
            )
            
            pattern.occurrence_count = occurrence_count
            pattern.avg_intensity = round(avg_intensity, 2) if avg_intensity else 0
            pattern.most_effective_strategy = strategies['strategy_name'] if strategies else None
            pattern.strategy_effectiveness_rate = round(strategies['avg_eff'], 2) if strategies else 0
            pattern.save()
        
        patterns = self.get_queryset()
        serializer = self.get_serializer(patterns, many=True)
        return Response(serializer.data)

class MoodTrendViewSet(viewsets.ReadOnlyModelViewSet):
    """Ruh hali trendlerini görüntüle."""
    serializer_class = MoodTrendSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return MoodTrend.objects.filter(user=self.request.user).order_by('-date')

    @action(detail=False, methods=['get'])
    def monthly_mood_analysis(self, request):
        """Son 30 günün ruh hali analizini yap."""
        user = request.user
        thirty_days_ago = now().date() - timedelta(days=30)
        
        moods = MoodEntry.objects.filter(
            user=user, date__gte=thirty_days_ago
        ).order_by('date')
        
        if not moods.exists():
            return Response({"message": "Yeterli veri yok"}, status=status.HTTP_404_NOT_FOUND)
        
        mood_data = []
        for mood in moods:
            mood_data.append({
                'date': mood.date,
                'mood': mood.mood_score,
                'anxiety': mood.anxiety_level,
                'stress': mood.stress_level
            })
        
        # Trend hesapla
        first_week_avg = MoodEntry.objects.filter(
            user=user,
            date__gte=thirty_days_ago,
            date__lt=thirty_days_ago + timedelta(days=7)
        ).aggregate(Avg('mood_score'))['mood_score__avg']
        
        last_week_avg = MoodEntry.objects.filter(
            user=user,
            date__gte=now().date() - timedelta(days=7)
        ).aggregate(Avg('mood_score'))['mood_score__avg']
        
        trend = 'improving' if last_week_avg and first_week_avg and last_week_avg > first_week_avg else \
                'declining' if last_week_avg and first_week_avg and last_week_avg < first_week_avg else 'stable'
        
        return Response({
            'mood_data': mood_data,
            'first_week_avg': round(first_week_avg, 2) if first_week_avg else 0,
            'last_week_avg': round(last_week_avg, 2) if last_week_avg else 0,
            'trend': trend
        })

class AchievementBadgeViewSet(viewsets.ReadOnlyModelViewSet):
    """Kullanıcı rozetlerini görüntüle."""
    serializer_class = AchievementBadgeSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return AchievementBadge.objects.filter(user=self.request.user).order_by('-earned_at')

    @action(detail=False, methods=['post'])
    def check_and_award_badges(self, request):
        """Kullanıcının hak kazandığı rozetleri kontrol et ve ver."""
        user = request.user
        awarded_badges = []
        
        # Check-in Serisi: 7 gün art arda
        from notifications.models import DailyCheckin
        today = now().date()
        streak = 0
        current_date = today
        
        while DailyCheckin.objects.filter(user=user, date=current_date, completed=True).exists():
            streak += 1
            current_date -= timedelta(days=1)
        
        if streak >= 7:
            badge, created = AchievementBadge.objects.get_or_create(
                user=user,
                badge_type='checkin_streak',
                defaults={
                    'title': '7 Günlük Check-in Serisi',
                    'description': '7 gün art arda günlük check-in yaptınız!'
                }
            )
            if created:
                awarded_badges.append(badge)
        
        # Tetikleyici Yönetimi: 50+ tetikleyici kaydı
        trigger_count = Trigger.objects.filter(user=user).count()
        if trigger_count >= 50:
            badge, created = AchievementBadge.objects.get_or_create(
                user=user,
                badge_type='trigger_management',
                defaults={
                    'title': 'Tetikleyici Yönetimi',
                    'description': '50 tetikleyici olayı kaydettiniz!'
                }
            )
            if created:
                awarded_badges.append(badge)
        
        serializer = self.get_serializer(awarded_badges, many=True)
        return Response({
            'newly_awarded': serializer.data,
            'total_badges': AchievementBadge.objects.filter(user=user).count()
        })
