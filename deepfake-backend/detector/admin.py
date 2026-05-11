from django.contrib import admin
from .models import AnalysisResult
from .models import DetectionResult


@admin.register(AnalysisResult)
class AnalysisResultAdmin(admin.ModelAdmin):
    list_display = ( "verdict", "confidence", "created_at")
    list_filter = ("verdict",)


@admin.register(DetectionResult)
class DetectionResultAdmin(admin.ModelAdmin):
    list_display = ("id", "file_name", "media_type", "verdict", "confidence", "created_at")
    search_fields = ("file_name", "verdict", "media_type")
    list_filter = ("media_type", "verdict", "created_at")
