from django.urls import path
from .views import (
    RegisterView,
    LoginView,
    register_page,
    login_page,
    profile_settings_page,
    settings_page,
)

urlpatterns = [
    path("register/", register_page, name="register-page"),
    path("login/", login_page, name="login-page"),

    path("profile/settings/", profile_settings_page, name="profile-settings-page"),
    path("settings/", settings_page, name="settings-page"),

    path("api/register/", RegisterView.as_view(), name="register-api"),
    path("api/login/", LoginView.as_view(), name="login-api"),
]
