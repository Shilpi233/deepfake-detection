import logging

from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.shortcuts import render
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .forms import ImageUploadForm
from .models import AnalysisResult, DetectionResult
from .notifications import send_registration_notification
from .services import get_inference_status, run_detection

logger = logging.getLogger(__name__)


def index(request):
    form = ImageUploadForm()
    return render(request, "index.html", {"form": form})



def analyze(request):
    if request.method == "POST":
        form = ImageUploadForm(request.POST, request.FILES)
        if form.is_valid():
            uploaded_file = request.FILES["image"]
            file_bytes = uploaded_file.read()
            uploaded_file.seek(0)

            result_obj = AnalysisResult.objects.create(
                image=uploaded_file,
                verdict="PENDING",
                confidence=0.0,
                raw_score=0.0,
                message="",
            )

            try:
                result = run_detection(uploaded_file.name, file_bytes, uploaded_file.content_type)
            except Exception as exc:
                result_obj.delete()
                return render(
                    request,
                    "index.html",
                    {"form": form, "error": f"Error processing image: {exc}"},
                )

            result_obj.verdict = result["verdict"]
            result_obj.confidence = result["confidence"]
            result_obj.raw_score = result["fake_score"]
            result_obj.message = (
                "AI-generated content likely detected."
                if result["verdict"] == "FAKE"
                else "No strong evidence of manipulation detected."
            )
            result_obj.save()

            return render(
                request,
                "result.html",
                {"result": result, "image_url": result_obj.image.url, "obj": result_obj},
            )

    return render(request, "index.html", {"form": ImageUploadForm()})



def history(request):
    results = AnalysisResult.objects.all()[:20]
    return render(request, "history.html", {"results": results})


class HealthCheckAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response(
            {
                "status": "ok",
                "service": "deepdetect-backend",
                "inference": get_inference_status(),
            }
        )


class LoginAPIView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        username = request.data.get("username", "").strip()
        password = request.data.get("password", "")

        if not username or not password:
            return Response(
                {"error": "Username and password are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if "@" in username:
            user_model = get_user_model()
            try:
                username = user_model.objects.get(email__iexact=username).username
            except user_model.DoesNotExist:
                pass

        user = authenticate(username=username, password=password)
        if user is None:
            return Response(
                {"error": "Invalid credentials."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if not user.is_active:
            return Response(
                {"error": "Account is disabled."},
                status=status.HTTP_403_FORBIDDEN,
            )

        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": {
                    "id": user.id,
                    "username": user.username,
                    "is_staff": user.is_staff,
                    "is_superuser": user.is_superuser,
                },
            },
            status=status.HTTP_200_OK,
        )


class RegisterAPIView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        username = request.data.get("username", "").strip()
        email = request.data.get("email", "").strip().lower()
        phone = request.data.get("phone", "").strip()
        password = request.data.get("password", "")

        if not username or not email or not password:
            return Response(
                {"error": "Username, email and password are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if phone:
            phone_validator = RegexValidator(
                regex=r"^[0-9]{10,15}$",
                message="Phone number must contain only digits and be 10 to 15 characters long.",
            )
            try:
                phone_validator(phone)
            except ValidationError as exc:
                return Response(
                    {"error": " ".join(exc.messages)},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        user_model = get_user_model()
        temp_user = user_model(username=username, email=email)

        try:
            validate_password(password=password, user=temp_user)
        except ValidationError as exc:
            return Response(
                {"error": " ".join(exc.messages)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if user_model.objects.filter(username__iexact=username).exists():
            return Response(
                {"error": "Username already exists."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if user_model.objects.filter(email__iexact=email).exists():
            return Response(
                {"error": "Email already registered."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = user_model.objects.create_user(
            username=username,
            email=email,
            password=password,
            is_active=True,
            is_staff=False,
            is_superuser=False,
        )

        notification_status = {"email_sent": False, "sms_sent": False}
        notification_warning = ""
        try:
            notification_status = send_registration_notification(
                username=username,
                email=user.email,
                phone=phone,
            )
        except Exception as exc:
            logger.exception("Registration notification failed for user_id=%s", user.id)
            notification_status = {"email_sent": False, "sms_sent": False}
            notification_warning = str(exc)

        return Response(
            {
                "message": "Registration successful. Please login.",
                "notifications": notification_status,
                "notification_warning": notification_warning,
                "user": {
                    "id": user.id,
                    "username": user.username,
                    "email": user.email,
                    "phone": phone,
                },
            },
            status=status.HTTP_201_CREATED,
        )


class MeAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        return Response(
            {
                "id": user.id,
                "username": user.username,
                "is_staff": user.is_staff,
                "is_superuser": user.is_superuser,
            }
        )


class DetectMediaAPIView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        upload = request.FILES.get("file")
        if not upload:
            return Response(
                {"error": "No file provided. Use form-data key: file"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not (upload.content_type.startswith("image/") or upload.content_type.startswith("video/")):
            return Response(
                {"error": "Unsupported file type. Upload image or video."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        file_bytes = upload.read()
        prediction = run_detection(upload.name, file_bytes, upload.content_type)
        inference_status = get_inference_status()
        analysis_note = (
            "Model-based inference active."
            if inference_status.get("mode") == "onnx"
            else "Approximate fallback mode active. Upload trained ONNX model for reliable classification."
        )

        record = DetectionResult.objects.create(**prediction)

        return Response(
            {
                "id": record.id,
                "file_name": record.file_name,
                "media_type": record.media_type,
                "verdict": record.verdict,
                "confidence": record.confidence,
                "fake_score": record.fake_score,
                "created_at": record.created_at,
                "inference": inference_status,
                "analysis_note": analysis_note,
            },
            status=status.HTTP_200_OK,
        )
