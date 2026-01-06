from django.core.mail import send_mail
import random
import os
from .models import OTP


def sendotp(x):
    otp = random.randit(10000,99000)


    send_mail(
    subject="Your OTP Code",
    message=f"Your OTP is {otp}",
    from_email=f"{os.environ.get('EMAIL_HOST_USER')}",
    recipient_list=[f"{x}"],
    fail_silently=False,
)
    OTP.objects.create(otp=otp)
    

