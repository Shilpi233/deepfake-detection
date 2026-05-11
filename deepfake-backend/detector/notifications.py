import base64
import json
from urllib import parse, request

from django.conf import settings
from django.core.mail import send_mail


def send_registration_notification(username: str, email: str, phone: str | None = None) -> dict:
    subject = "DeepDetect registration successful"
    message = (
        f"Hello {username},\n\n"
        "Your account has been successfully registered in DeepDetect System.\n"
        "You can now log in securely with your credentials.\n\n"
        "If you did not create this account, please ignore this message."
    )

    notification_status = {"email_sent": False, "sms_sent": False}

    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[email],
        fail_silently=False,
    )
    notification_status["email_sent"] = True

    if phone and settings.TWILIO_ACCOUNT_SID and settings.TWILIO_AUTH_TOKEN and settings.TWILIO_FROM_NUMBER:
        sms_message = (
            f"DeepDetect: {username}, your account is registered successfully. "
            "You can now login securely."
        )
        url = f"https://api.twilio.com/2010-04-01/Accounts/{settings.TWILIO_ACCOUNT_SID}/Messages.json"
        payload = parse.urlencode(
            {
                "To": phone,
                "From": settings.TWILIO_FROM_NUMBER,
                "Body": sms_message,
            }
        ).encode("utf-8")
        credentials = f"{settings.TWILIO_ACCOUNT_SID}:{settings.TWILIO_AUTH_TOKEN}".encode("utf-8")
        encoded_credentials = base64.b64encode(credentials).decode("utf-8")
        sms_request = request.Request(url, data=payload, method="POST")
        sms_request.add_header("Authorization", f"Basic {encoded_credentials}")
        sms_request.add_header("Content-Type", "application/x-www-form-urlencoded")

        with request.urlopen(sms_request, timeout=15) as response:
            response_payload = json.loads(response.read().decode("utf-8"))
            if response_payload.get("sid"):
                notification_status["sms_sent"] = True

    return notification_status