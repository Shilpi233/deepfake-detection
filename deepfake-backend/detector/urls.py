from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from . import views
from .views import DetectMediaAPIView, HealthCheckAPIView, LoginAPIView, MeAPIView, RegisterAPIView

urlpatterns = [
    path("health/", HealthCheckAPIView.as_view(), name="health-check"),
    path("auth/register/", RegisterAPIView.as_view(), name="auth-register"),
    path("auth/login/", LoginAPIView.as_view(), name="auth-login"),
    path("auth/refresh/", TokenRefreshView.as_view(), name="auth-refresh"),
    path("auth/me/", MeAPIView.as_view(), name="auth-me"),
    path("detect/", DetectMediaAPIView.as_view(), name="detect-media"),
    path("", views.index, name="index"),
    path("analyze/", views.analyze, name="analyze"),
    path("history/", views.history, name="history"),
]
