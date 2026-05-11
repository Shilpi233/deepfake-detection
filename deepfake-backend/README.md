# DeepDetect Django Backend

This backend powers your DeepDetect frontend with a Django + DRF API.

## Features
- Health check endpoint
- Media detection endpoint (`image/*` and `video/*`)
- SQLite logging of every detection result
- CORS enabled for frontend integration in development

## API Endpoints
- `GET /api/v1/health/`
- `POST /api/v1/auth/register/`
- `POST /api/v1/auth/login/`
- `POST /api/v1/auth/refresh/`
- `GET /api/v1/auth/me/`
- `POST /api/v1/detect/` (form-data key: `file`)

Example response:

```json
{
  "id": 1,
  "file_name": "sample.jpg",
  "media_type": "image",
  "verdict": "FAKE",
  "confidence": 87.24,
  "fake_score": 0.8724,
  "created_at": "2026-04-22T10:00:00Z"
}
```

## Setup (Windows PowerShell)

```powershell
cd "c:\Users\Lenovo\Downloads\Deep Detect System\deepfake-backend"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Server will run at `http://127.0.0.1:8000`.

## Create Superuser

```powershell
cd "c:\Users\Lenovo\Downloads\Deep Detect System\deepfake-backend"
.\.venv\Scripts\Activate.ps1
$env:DJANGO_SUPERUSER_USERNAME="admin"
$env:DJANGO_SUPERUSER_EMAIL="admin@deepdetect.local"
$env:DJANGO_SUPERUSER_PASSWORD="Admin@12345"
python manage.py createsuperuser --noinput
```

After first login, change the password immediately:

```powershell
python manage.py changepassword admin
```

Users can login only after successful registration.

## Auth Flow
- Register first from frontend `register.html`
- Then login from `login.html`
- Frontend auto refreshes access token using refresh token
- Auto logout is applied on token expiry/refresh failure
- Session timeout: 30 minutes max
- Inactivity timeout: 10 minutes

## Gmail SMTP Setup

1. Copy [.env.example](.env.example) to [.env](.env)
2. Fill in your Gmail address and Google App Password
3. Restart the backend

Use these environment variables for real email delivery:

```powershell
$env:DJANGO_EMAIL_BACKEND="django.core.mail.backends.smtp.EmailBackend"
$env:DJANGO_EMAIL_HOST="smtp.gmail.com"
$env:DJANGO_EMAIL_PORT="587"
$env:DJANGO_EMAIL_USE_TLS="true"
$env:DJANGO_EMAIL_HOST_USER="yourgmail@gmail.com"
$env:DJANGO_EMAIL_HOST_PASSWORD="your-app-password"
$env:DJANGO_DEFAULT_FROM_EMAIL="DeepDetect <yourgmail@gmail.com>"
```

If Gmail has 2-factor authentication enabled, use a Google App Password, not your normal Gmail password.

Recommended quick setup for local development:

```powershell
copy .env.example .env
notepad .env
```

## SMS Setup

SMS is optional. To send SMS on registration, set:

```powershell
$env:TWILIO_ACCOUNT_SID="..."
$env:TWILIO_AUTH_TOKEN="..."
$env:TWILIO_FROM_NUMBER="+1234567890"
```

If phone is not provided, registration still works and email notification is sent.

## Connect with Frontend
Your `tryitnow.html` is already configured to call:
- `http://127.0.0.1:8000/api/v1/detect/`

So run backend first, then open frontend page.

## Plug In Real AI Model
Real inference now supports ONNX models. Put your model file at:
- `deepfake-backend/models/deepfake.onnx`

Or configure a custom path using environment variable:
- `DEEPFAKE_ONNX_MODEL_PATH`

Optional model configuration:
- `DEEPFAKE_MODEL_INPUT_SIZE` (default: 224)
- `DEEPFAKE_MODEL_FAKE_INDEX` (default: 1)
- `DEEPFAKE_DECISION_THRESHOLD` (default: 0.5)
- `DEEPFAKE_MODEL_LAYOUT` (`NCHW` or `NHWC`, default auto)
- `DEEPFAKE_MODEL_MEAN` (default: `0.485,0.456,0.406`)
- `DEEPFAKE_MODEL_STD` (default: `0.229,0.224,0.225`)

Health endpoint returns whether ONNX model is loaded:
- `GET /api/v1/health/`

If model is not loaded, backend automatically uses fallback heuristics.

For accurate results, use a deepfake classifier ONNX model with a 4D image input tensor and 3 channels.
