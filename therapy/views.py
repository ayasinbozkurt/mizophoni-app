from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q
from django.utils.timezone import now
from .models import TherapyPlan, InterventionTechnique, TherapistNote, PatientAssignment
from .serializers import TherapyPlanSerializer, InterventionTechniqueSerializer, TherapistNoteSerializer, PatientAssignmentSerializer

class IsTherapist(permissions.BasePermission):
    """Sadece terapeut kullanıcılar için permission."""
    def has_permission(self, request, view):
        return request.user and getattr(request.user, 'is_therapist', False)

class TherapyPlanViewSet(viewsets.ModelViewSet):
    """Terapi planlarını yönet."""
    serializer_class = TherapyPlanSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if getattr(user, 'is_therapist', False):
            # Terapeut: kendi hastalarının planlarını görür
            return TherapyPlan.objects.filter(therapist=user)
        else:
            # Hasta: kendi planlarını görür
            return TherapyPlan.objects.filter(patient=user)

    def perform_create(self, serializer):
        # Hasta kendi planını oluşturamaz, terapeut oluşturur
        if getattr(self.request.user, 'is_therapist', False):
            serializer.save()
        else:
            return Response({"error": "Sadece terapeut planı oluşturabilir."}, status=status.HTTP_403_FORBIDDEN)

    @action(detail=True, methods=['get'])
    def progress_details(self, request, pk=None):
        """Detaylı ilerleme bilgisi."""
        plan = self.get_object()
        
        return Response({
            "therapy_plan": TherapyPlanSerializer(plan).data,
            "progress_percentage": plan.progress_percentage,
            "completed_sessions": plan.completed_sessions,
            "planned_sessions": plan.total_planned_sessions,
            "remaining_sessions": (plan.total_planned_sessions - plan.completed_sessions) if plan.total_planned_sessions else None,
        })

class InterventionTechniqueViewSet(viewsets.ModelViewSet):
    """Müdahale tekniklerini yönet."""
    serializer_class = InterventionTechniqueSerializer
    permission_classes = [permissions.IsAuthenticated, IsTherapist]

    def get_queryset(self):
        return InterventionTechnique.objects.filter(therapy_plan__therapist=self.request.user)

    def perform_create(self, serializer):
        serializer.save()

    @action(detail=False, methods=['get'])
    def active_techniques(self, request):
        """Aktif olan (devam eden) teknikleri getir."""
        techniques = self.get_queryset().filter(status='in_progress')
        serializer = self.get_serializer(techniques, many=True)
        return Response(serializer.data)

class TherapistNoteViewSet(viewsets.ModelViewSet):
    """Terapeut notlarını yönet."""
    serializer_class = TherapistNoteSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if getattr(user, 'is_therapist', False):
            # Terapeut: kendi notlarını görür
            return TherapistNote.objects.filter(therapist=user)
        else:
            # Hasta: kendi notlarını görür
            return TherapistNote.objects.filter(patient=user)

    def perform_create(self, serializer):
        if getattr(self.request.user, 'is_therapist', False):
            serializer.save(therapist=self.request.user)
        else:
            return Response({"error": "Sadece terapeut not yazabilir."}, status=status.HTTP_403_FORBIDDEN)

    @action(detail=False, methods=['get'])
    def recent_sessions(self, request):
        """Son 10 seans notunu getir."""
        notes = self.get_queryset()[:10]
        serializer = self.get_serializer(notes, many=True)
        return Response(serializer.data)

class PatientAssignmentViewSet(viewsets.ModelViewSet):
    """Hasta-terapeut atamalarını yönet."""
    serializer_class = PatientAssignmentSerializer
    permission_classes = [permissions.IsAuthenticated, IsTherapist]

    def get_queryset(self):
        return PatientAssignment.objects.filter(therapist=self.request.user, status='active')

    def perform_create(self, serializer):
        serializer.save()

    @action(detail=False, methods=['get'])
    def my_patients(self, request):
        """Terapeut'in aktif hastaları."""
        assignments = self.get_queryset()
        serializer = self.get_serializer(assignments, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def unassign(self, request, pk=None):
        """Hastayı kaldır."""
        assignment = self.get_object()
        assignment.status = 'inactive'
        assignment.unassigned_date = now().date()
        assignment.save()
        return Response({"status": "Hasta kaldırıldı."})
