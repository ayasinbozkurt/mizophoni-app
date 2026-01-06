from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.utils.timezone import now
from datetime import timedelta
from .models import Notification, NotificationPreference, DailyCheckin
from .serializers import NotificationSerializer, NotificationPreferenceSerializer, DailyCheckinSerializer

class NotificationViewSet(viewsets.ModelViewSet):
    """Kullanıcı bildirimlerini yönet."""
    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user)

    @action(detail=False, methods=['get'])
    def unread(self, request):
        """Okunmamış bildirimleri getir."""
        unread_notifications = Notification.objects.filter(user=request.user, is_read=False)
        serializer = self.get_serializer(unread_notifications, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def mark_as_read(self, request, pk=None):
        """Bildirimi okunmuş olarak işaretle."""
        notification = self.get_object()
        notification.is_read = True
        notification.save()
        return Response({"status": "Bildirim okunmuş olarak işaretlendi."})

    @action(detail=False, methods=['post'])
    def mark_all_as_read(self, request):
        """Tüm bildirimleri okunmuş olarak işaretle."""
        Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        return Response({"status": "Tüm bildirimler okunmuş olarak işaretlendi."})

class NotificationPreferenceViewSet(viewsets.ViewSet):
    """Bildirim tercihlerini yönet."""
    permission_classes = [permissions.IsAuthenticated]

    def list(self, request):
        """Bildirim tercihlerini getir."""
        preference, created = NotificationPreference.objects.get_or_create(user=request.user)
        serializer = NotificationPreferenceSerializer(preference)
        return Response(serializer.data)

    def update(self, request):
        """Bildirim tercihlerini güncelle."""
        preference, created = NotificationPreference.objects.get_or_create(user=request.user)
        serializer = NotificationPreferenceSerializer(preference, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class DailyCheckinViewSet(viewsets.ModelViewSet):
    """Günlük check-in yönetimi."""
    serializer_class = DailyCheckinSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return DailyCheckin.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=False, methods=['get'])
    def today_checkin(self, request):
        """Bugünün check-in'ini getir."""
        today = now().date()
        checkin = DailyCheckin.objects.filter(user=request.user, date=today).first()
        
        if not checkin:
            return Response({"message": "Bugün henüz check-in yapılmadı."}, status=status.HTTP_404_NOT_FOUND)
        
        serializer = self.get_serializer(checkin)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def checkin_streak(self, request):
        """Check-in serisini hesapla (kaç gün art arda yapıldı)."""
        today = now().date()
        streak = 0
        current_date = today
        
        while True:
            if DailyCheckin.objects.filter(user=request.user, date=current_date, completed=True).exists():
                streak += 1
                current_date -= timedelta(days=1)
            else:
                break
        
        return Response({"checkin_streak": streak, "date": today})

    @action(detail=False, methods=['get'])
    def weekly_completion_rate(self, request):
        """Haftalık check-in tamamlama oranı."""
        seven_days_ago = now().date() - timedelta(days=7)
        total = DailyCheckin.objects.filter(
            user=request.user, 
            date__gte=seven_days_ago
        ).count()
        completed = DailyCheckin.objects.filter(
            user=request.user,
            date__gte=seven_days_ago,
            completed=True
        ).count()
        
        completion_rate = (completed / total * 100) if total > 0 else 0
        
        return Response({
            "total_checkins": total,
            "completed_checkins": completed,
            "completion_rate": round(completion_rate, 2)
        })
