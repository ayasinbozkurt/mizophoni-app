from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate
from django.contrib import messages
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.authtoken.models import Token
from rest_framework.authtoken.views import ObtainAuthToken
from .serializers import UserSerializer
from .models import User
from django.contrib.auth.decorators import login_required
from .forms import ProfileUpdateForm

def register_page(request):
    if request.method == 'POST':
        serializer = UserSerializer(data=request.POST)
        if serializer.is_valid():
            user = serializer.save()
            login(request, user)
            messages.success(request, "Kayıt başarılı! Hoş geldiniz.")
            return redirect('/')
        else:
            for error in serializer.errors.values():
                messages.error(request, error)
    return render(request, 'users/register.html')

def login_page(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, "Giriş başarılı!")
            return redirect('/')
        else:
            messages.error(request, "Geçersiz kullanıcı adı veya şifre.")
    return render(request, 'users/login.html')

class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    permission_classes = (permissions.AllowAny,)
    serializer_class = UserSerializer

class LoginView(ObtainAuthToken):
    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data,
                                           context={'request': request})
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        token, created = Token.objects.get_or_create(user=user)
        return Response({
            'token': token.key,
            'user_id': user.pk,
            'email': user.email
        })

@login_required
def profile_settings_page(request):
    user = request.user
    if request.method == "POST":
        form = ProfileUpdateForm(request.POST, instance=user)
        if form.is_valid():
            form.save()
            messages.success(request, "Profil bilgileri güncellendi.")
            return redirect("profile-settings-page")
    else:
        form = ProfileUpdateForm(instance=user)

    return render(request, "users/profile_settings.html", {"form": form})

@login_required
def settings_page(request):
    return render(request, "users/settings.html")