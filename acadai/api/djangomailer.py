import random
import os
from django.core.mail import send_mail
from .models import OTP
from django.utils import timezone
from datetime import timedelta
from django.conf import settings

def sendotp(user):
 
    otp = random.randint(10000, 99000)

   
    OTP.objects.create(
        user=user,
        otp=str(otp),
        created_at=timezone.now()
    )

    try:
        
        send_mail(
            subject="Your OTP Code",
            message=f"Your OTP is {otp}",
            from_email=settings.EMAIL_HOST_USER,
            recipient_list=[user.email],
            fail_silently=False,
        )
    except Exception as e:
        print(f"[OTP WARNING] Could not send OTP email: {e}")
        print(f"OTP for {user.email}: {otp} (shown in console for dev)")
