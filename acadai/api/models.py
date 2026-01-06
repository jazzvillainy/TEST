import uuid
from django.db import models
from django.contrib.auth.models import  AbstractUser, BaseUserManager
from django.utils import timezone
from datetime import timedelta

class UserManager(BaseUserManager):
    """
    Conventional Practice: A custom manager is required when removing 
    the 'username' field to handle user creation via email.
    """
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("The Email field must be set")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        return self.create_user(email, password, **extra_fields)

class OTP(models.Model):
    user = models.ForeignKey("User", on_delete=models.CASCADE)
    otp = models.CharField(max_length=5)
    created_at = models.DateTimeField(auto_now_add=True)

    def is_valid(self):
        # OTP expires after 10 minutes
        return timezone.now() < self.created_at + timedelta(minutes=10)


class User(AbstractUser):
    username = None
    email  = models.EmailField(unique=True) 
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    firstname = models.CharField(max_length=100)
    lastname = models.CharField(max_length=100)
    isEmailVerified = models.BooleanField(default=False)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['firstname', 'lastname']

    objects = UserManager()

    def __str__(self):
        return self.email

    


class Exam(models.Model):
    # Conventional UUID setup for primary keys
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=255)
    course = models.CharField(max_length=200)
    duration = models.PositiveIntegerField(help_text="Duration in minutes")
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


    def __str__(self):
        return self.title

class Question(models.Model):
    QUESTION_TYPES = (
        ('ESSAY', 'Essay'),
        ('OBJ', 'Objective'),
    )
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    # The ForeignKey automatically knows to point to the UUID now
    exam = models.ForeignKey(Exam, related_name='questions', on_delete=models.CASCADE)
    text = models.TextField()
    question_type = models.CharField(max_length=10, choices=QUESTION_TYPES)
    correct_answer = models.TextField() 
    point_value = models.IntegerField(default=1)

    def __str__(self):
        return f"{self.question_type} - {self.text[:50]}"


      

class Choice(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    question = models.ForeignKey(Question, related_name='choices', on_delete=models.CASCADE)
    text = models.CharField(max_length=255)

    def __str__(self):
        return self.text

class Submission(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey(User, on_delete=models.CASCADE)
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE)
    submitted_answers = models.JSONField()
    grade = models.FloatField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Submission {self.id} by {self.student.email}"