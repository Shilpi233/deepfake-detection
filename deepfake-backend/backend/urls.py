from pathlib import Path
from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.generic import RedirectView
from django.views.static import serve

FRONTEND_DIR = Path(__file__).resolve().parents[2] / "deepfake-frontend"

urlpatterns = [
    path("", RedirectView.as_view(url="/index.html", permanent=False), name="frontend-home"),
    path("admin/", admin.site.urls),
    path("api/v1/", include("detector.urls")),
    path("admin/", admin.site.urls),
    path("", include("detector.urls")),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += [
        re_path(r"^(?P<path>.*)$", serve, {"document_root": str(FRONTEND_DIR)}),
    ]
