from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from .services import AISuggestionService

class AISuggestionView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, *args, **kwargs):
        trigger_data = request.data
        if not trigger_data.get('sound_source') or not trigger_data.get('intensity'):
            return Response({"error": "sound_source and intensity are required."}, status=status.HTTP_400_BAD_REQUEST)
        
        suggestions = AISuggestionService.get_suggestions(trigger_data, user=request.user)
        return Response({"suggestions": suggestions}, status=status.HTTP_200_OK)

class AIChatView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, *args, **kwargs):
        message = request.data.get('message')
        if not message:
            return Response({"error": "message is required."}, status=status.HTTP_400_BAD_REQUEST)
        
        response = AISuggestionService.get_chat_response(message, user=request.user)
        return Response({"response": response}, status=status.HTTP_200_OK)

class CBTGuideView(APIView):
    """
    AI Rehber Rolü: Mizofoni konusunda uzmanlaşmış BDT asistanı
    Kullanıcıya tetiklenme olayından sonra "Otomatik Düşünce Kaydı" (Automatic Thought Record) tutmasına rehberlik eder.
    
    Endpoint'i kullanarak:
    POST /api/cbt-guide/
    {
        "message": "Kullanıcının yanıtı",
        "step": "olay|tetikleyici|duygu_beden|otomatik_dusunce|bilissel_carpitma|alternatif_dusunce"
    }
    """
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, *args, **kwargs):
        message = request.data.get('message')
        step = request.data.get('step')  # Hangi adımda olunduğu
        context = request.data.get('context', {})  # Ek bilgiler için context
        
        if not message:
            return Response({"error": "message is required."}, status=status.HTTP_400_BAD_REQUEST)
        
        if not step:
            return Response({"error": "step is required. Allowed: olay, tetikleyici, duygu_beden, otomatik_dusunce, bilissel_carpitma, alternatif_dusunce"}, status=status.HTTP_400_BAD_REQUEST)
        
        allowed_steps = ['olay', 'tetikleyici', 'duygu_beden', 'otomatik_dusunce', 'bilissel_carpitma', 'alternatif_dusunce']
        if step not in allowed_steps:
            return Response({"error": f"Invalid step. Allowed: {', '.join(allowed_steps)}"}, status=status.HTTP_400_BAD_REQUEST)
        
        response = AISuggestionService.get_cbt_guide_response(message, user=request.user, step=step, context=context)
        
        return Response({
            "response": response,
            "current_step": step,
            "next_steps": allowed_steps[allowed_steps.index(step) + 1:] if step != allowed_steps[-1] else []
        }, status=status.HTTP_200_OK)

class PersonalizedRecommendationsView(APIView):
    """Kullanıcının geçmiş verilerine dayanarak kişiselleştirilmiş öneriler."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        recommendations = AISuggestionService.get_personalized_recommendations(request.user)
        return Response({"recommendations": recommendations}, status=status.HTTP_200_OK)

class ProgressAnalysisView(APIView):
    """Kullanıcının ilerlemesinin AI analizi."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        progress_data = AISuggestionService.analyze_progress(request.user)
        
        # İlerleme değerlendirmesi
        intensity_improvement_text = ""
        if progress_data['intensity_improvement'] > 0:
            intensity_improvement_text = f"Tetikleyici yoğunluğu {progress_data['intensity_improvement']:.1f} puan iyileşti."
        elif progress_data['intensity_improvement'] < 0:
            intensity_improvement_text = f"Tetikleyici yoğunluğu {abs(progress_data['intensity_improvement']):.1f} puan arttı."
        else:
            intensity_improvement_text = "Tetikleyici yoğunluğu aynı kaldı."
        
        return Response({
            "progress_analysis": progress_data,
            "interpretation": intensity_improvement_text,
            "strategy_effectiveness": round(progress_data['avg_strategy_effectiveness'], 2),
            "overall_mood": round(progress_data['mood_trend'], 2)
        }, status=status.HTTP_200_OK)

class ExposureTherapySessionView(APIView):
    """Maruz Kalma Terapisi seanslarını kaydet ve analiz et."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        """Yeni bir maruz kalma seanını kaydet."""
        data = request.data
        
        sound_type = data.get('sound_type')
        duration = data.get('duration')  # saniye cinsinden
        avg_tolerance = data.get('avg_tolerance')  # 0-100
        max_tolerance = data.get('max_tolerance')  # 0-100
        
        if not all([sound_type, duration, avg_tolerance is not None]):
            return Response(
                {"error": "sound_type, duration, and avg_tolerance are required."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # TODO: Veritabanında ExposureTherapySession modeli oluşturulduktan sonra şu satırı aktifleştir:
        # session = ExposureTherapySession.objects.create(
        #     user=request.user,
        #     sound_type=sound_type,
        #     duration=duration,
        #     avg_tolerance=avg_tolerance,
        #     max_tolerance=max_tolerance
        # )
        
        return Response({
            "message": "Seans başarıyla kaydedildi",
            "tolerance_increase": max(0, avg_tolerance // 10)  # Her %10 için 1 puan
        }, status=status.HTTP_201_CREATED)

    def get(self, request):
        """Kullanıcının maruz kalma terapisi seanslarını getir."""
        # TODO: Veritabanında ExposureTherapySession modeli oluşturulduktan sonra:
        # sessions = ExposureTherapySession.objects.filter(user=request.user).order_by('-created_at')
        # serializer = ExposureTherapySessionSerializer(sessions, many=True)
        # return Response(serializer.data)
        
        return Response({
            "message": "Seans veri tabanı entegrasyonu henüz hazır değil"
        }, status=status.HTTP_200_OK)

