from django.db import models


class AnalysisResult(models.Model):
    image = models.ImageField(upload_to="upload/")
    verdict = models.CharField(max_length=10)
    confidence = models.FloatField()
    raw_score = models.FloatField(default=0.0)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.verdict} - {self.confidence}% ({self.created_at:%d %b %y})"

    class Meta:
        ordering = ["-created_at"]


class DetectionResult(models.Model):
    file_name = models.CharField(max_length=255)
    media_type = models.CharField(max_length=16)
    fake_score = models.FloatField()
    confidence = models.FloatField()
    verdict = models.CharField(max_length=8)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.file_name} - {self.verdict} ({self.confidence:.2f}%)"
