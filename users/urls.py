from django.urls import path
from .views import (RegisterView, LoginView, MeView, LogoutView, GoogleLoginView,
                    CsrfView, RefreshView, ReauthenticateView, LogoutAllView, AICoachSettingsView)

urlpatterns = [
    path("csrf/", CsrfView.as_view()),
    path("google/", GoogleLoginView.as_view()),
    path("register/", RegisterView.as_view()),
    path("login/", LoginView.as_view()),
    path("me/", MeView.as_view()),
    path("coach-settings/connection-test/", AICoachSettingsView.as_view()),
    path("coach-settings/", AICoachSettingsView.as_view()),
    path("logout/", LogoutView.as_view()),
    path("logout-all/", LogoutAllView.as_view()),
    path("reauthenticate/", ReauthenticateView.as_view()),
    path("token/refresh/", RefreshView.as_view()),
    path("refresh/", RefreshView.as_view()),
]
