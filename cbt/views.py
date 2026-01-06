from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import CBTModule, CBTExercise, UserCBTProgress, AutomaticThoughtRecord
from .serializers import CBTModuleSerializer, CBTExerciseSerializer, UserCBTProgressSerializer, AutomaticThoughtRecordSerializer

class CBTModuleViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = CBTModule.objects.all().order_by('order')
    serializer_class = CBTModuleSerializer
    permission_classes = [permissions.IsAuthenticated]

class UserCBTProgressViewSet(viewsets.ModelViewSet):
    serializer_class = UserCBTProgressSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return UserCBTProgress.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class AutomaticThoughtRecordViewSet(viewsets.ModelViewSet):
    """BDT Otomatik Düşünce Kaydı API"""
    serializer_class = AutomaticThoughtRecordSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return AutomaticThoughtRecord.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user, completed=True)

    @action(detail=False, methods=['get'])
    def recent(self, request):
        """Son kaydedilen 5 düşünce kaydını getir"""
        records = self.get_queryset()[:5]
        serializer = self.get_serializer(records, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """Kullanıcının BDT istatistikleri"""
        records = self.get_queryset()
        
        stats = {
            'total_records': records.count(),
            'most_common_sound': None,
            'average_intensity': 0,
            'most_common_emotion': None,
            'common_distortions': {}
        }

        if records.exists():
            from django.db.models import Avg, Count
            from collections import Counter
            
            # En sık ses türü
            sound_counts = records.values('sound_source').annotate(count=Count('id')).order_by('-count').first()
            if sound_counts:
                stats['most_common_sound'] = sound_counts['sound_source']
            
            # Ortalama şiddet
            avg_intensity = records.aggregate(Avg('intensity_score'))['intensity_score__avg']
            stats['average_intensity'] = round(avg_intensity, 1) if avg_intensity else 0
            
            # En sık bilişsel çarpıtma
            distortions = records.values('cognitive_distortion').annotate(count=Count('id')).order_by('-count')
            for d in distortions:
                if d['cognitive_distortion']:
                    stats['common_distortions'][d['cognitive_distortion']] = d['count']
            
            # En sık duygu
            all_emotions = []
            for record in records:
                all_emotions.extend(record.emotions)
            if all_emotions:
                emotion_counter = Counter(all_emotions)
                stats['most_common_emotion'] = emotion_counter.most_common(1)[0][0]
        
        return Response(stats)
