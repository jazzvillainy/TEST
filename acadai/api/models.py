import uuid
from django.db import models
from django.contrib.auth.models import User, AbstractUser

class OTP(models.Model):
      otp = models.IntegerField(max_length=5)

class User(AbstractUser):
    # Overriding the default ID with a UUID
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    firstName = models.CharField(max_length=100)
    lastName = models.CharField(max_length=100)
    isEmailVerified = models.BooleanField(default=False)
    generatedtoken = models.ForeignKey(OTP)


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
        return f"Submission {self.id} by {self.student.username}"