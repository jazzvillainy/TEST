import google.generativeai as genai
import time
import json
import os
from django.db import transaction
from rest_framework import generics, status, views
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.authtoken.models import Token
from rest_framework.authtoken.views import ObtainAuthToken
from .models import User, Exam, Question, Submission, OTP
from .serializers import ExamSerializer, SubmissionSerializer, SubmissionDetailSerializer
from .djangomailer import sendotp
from rest_framework.authtoken.serializers import AuthTokenSerializer
from rest_framework import serializers
from django.contrib.auth import authenticate


# AI Configuration
GEMINI_MODEL_ID = "gemini-2.5-flash-preview-09-2025"
# remember the API key is provided by the execution environment different from node js

genai.configure(api_key=os.environ.get("GEMINI_API_KEY")) 
ai_model = genai.GenerativeModel(GEMINI_MODEL_ID)





class RegisterView(views.APIView):
    """
    CONVENTIONAL: Handles user registration using the Email-based Custom UUID User model.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get('email')
        password = request.data.get('password')
        firstname = request.data.get('firstname')
        lastname = request.data.get('lastname')

        # Validation: Ensure all Identity and Profile fields are present
        if not email or not password:
            return Response(
                {"error": "Email and password are required"}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if not firstname or not lastname:
            return Response(
                {"error": "First and last names are required"}, 
                status=status.HTTP_400_BAD_REQUEST
            )

        # Integrity Check: Ensure the Identity hasn't already been registered
        if User.objects.filter(email=email).exists():
            return Response(
                {"error": "A user with this email already exists"}, 
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            # Create the User instance using the Custom Manager
            user = User.objects.create_user(
                email=email,
                password=password, 
                firstname=firstname,
                lastname=lastname
            )

            # Verification Flow: Trigger the OTP generation
            sendotp(user)
            
            # Authorization: Generate token for immediate session access (optional)
            token, _ = Token.objects.get_or_create(user=user)

            return Response({
                "message": "Registration successful. Please verify your email.",
                "token": token.key,
                "user_id": str(user.id),
                "email": user.email
            }, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            return Response(
                {"error": "Registration failed", "details": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class EmailAuthTokenSerializer(AuthTokenSerializer):
    """
    Conventional Practice: Overriding the default AuthTokenSerializer 
    to use 'email' instead of 'username' for the Login view.
    """
    username = None 
    email = serializers.EmailField()

    def validate(self, attrs):
        email = attrs.get('email')
        password = attrs.get('password')

        if email and password:
            user = authenticate(
                request=self.context.get('request'),
                email=email, 
                password=password
            )
            if not user:
                raise serializers.ValidationError(
                    'Unable to log in with provided credentials.', 
                    code='authorization'
                )
        else:
            raise serializers.ValidationError(
                'Must include "email" and "password".', 
                code='authorization'
            )

        attrs['user'] = user
        return attrs


class VerifyOTP(ObtainAuthToken):

    permission_classes = [AllowAny]
    def post(self, request):
        # response = super(VerifyOTP, self).post(request)
        # token_key = Token.objects.get(key=response.data['token'])
        token_key = request.data.get("token")
        otp_value = request.data.get("otp")

        if not token_key or not otp_value:
            return Response(
                {"error": "Token and OTP required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        

        try:
            token = Token.objects.get(key=token_key)
            user = token.user
        except Token.DoesNotExist:
            return Response(
                {"error": "Invalid token"},
                status=status.HTTP_401_UNAUTHORIZED
            )

        otp_obj = OTP.objects.filter(user=user, otp=otp_value).first()

        if not otp_obj or not otp_obj.is_valid():
            return Response(
        {"error": "Invalid or expired OTP"},
        status=status.HTTP_400_BAD_REQUEST
    )

        user.isEmailVerified = True
        user.save()

        otp_obj.delete()

        return Response({"message": "Email verified successfully"})

class LoginView(ObtainAuthToken):
    """
    CONVENTIONAL: Overriding the login logic to use Email and enforce Verification.
    """
    serializer_class = EmailAuthTokenSerializer

    def post(self, request, *args, **kwargs):
        # EASY SOLUTION: Manually initialize and validate the custom serializer
        # This prevents the parent ObtainAuthToken from looking for a 'username'
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']

        # Enforce Email Verification logic
        if not user.isEmailVerified:
             return Response(
                 {"error": "Please verify your email with the OTP sent."}, 
                 status=status.HTTP_403_FORBIDDEN
             )

        token, _ = Token.objects.get_or_create(user=user)
        return Response({
            'token': token.key,
            'user_id': str(user.id),
            'email': user.email
        }, status=status.HTTP_200_OK)

class ExamListView(generics.ListAPIView):

    queryset = Exam.objects.all()
    serializer_class = ExamSerializer
    permission_classes = [AllowAny]

class ExamDetailView(generics.RetrieveAPIView):
    
   # Returns a single Exam with all its nested Questions and Choices.
    
    queryset = Exam.objects.all()
    serializer_class = ExamSerializer
    permission_classes = [AllowAny]

class SubmissionDetailView(generics.RetrieveAPIView):
    permission_classes = [IsAuthenticated]
    queryset = Submission.objects.all()
    serializer_class = SubmissionDetailSerializer

class SubmitExamView(views.APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, exam_id):
        try:
            exam = Exam.objects.get(id=exam_id)
        except (Exam.DoesNotExist, ValueError):
            return Response({"error": "Exam not found"}, status=status.HTTP_404_NOT_FOUND)

        student_answers = request.data.get('answers', {})
        total_score = 0
        total_possible = 0
        questions = exam.questions.all()

        try:
            # TRANSACTION ATOMIC: Conventional method for rolling back changes on failure
            with transaction.atomic():
                for question in questions:
                    total_possible += question.point_value

                    student_answer = student_answers.get(str(question.id), "")

                    # its obvious that this one is automated grading for Objective (OBJ) questions
                    if question.question_type == 'OBJ':
                        if student_answer and str(student_answer).strip().lower() == str(question.correct_answer).strip().lower():
                            total_score += question.point_value

                    # llm grading for the win
                    elif question.question_type == 'ESSAY':
                        if not student_answer or not str(student_answer).strip():
                            continue
                        
                        # Grade using Gemini with Retry logic 
                        is_correct = self.grade_essay_with_backoff(
                            question.text, 
                            question.correct_answer, 
                            student_answer
                        )
                        
                        if is_correct:
                            total_score += question.point_value

            
                final_grade = (total_score / total_possible) * 100 if total_possible > 0 else 0

                # Save the submission record
                submission = Submission.objects.create(
                    student=request.user,
                    exam=exam,
                    submitted_answers=student_answers,
                    grade=final_grade
                )

                return Response({
                    "message": "Submission successful",
                    "score": final_grade,
                    "total_points": total_score,
                    "out_of": total_possible,
                    "submission_id": str(submission.id)
                }, status=status.HTTP_201_CREATED)

        except Exception as e:
            # If AI fails after all retries, the transaction rolls back 
          
            return Response({
                "error": "Automated grading service encountered a network error. Please try again.",
                "details": str(e)
            }, status=status.HTTP_503_SERVICE_UNAVAILABLE)

    def grade_essay_with_backoff(self, question, reference, answer):
        """
        Retries the AI API call using Exponential Backoff: 1s, 2s, 4s, 8s, 16s.
        """
        delays = [1, 2, 4, 8, 16]
        for i, delay in enumerate(delays):
            try:
                return self.call_grading_api(question, reference, answer)
            except Exception as e:
                # On the final attempt, we raise the exception to trigger the transaction rollback
                if i == len(delays) - 1:
                    raise e
                time.sleep(delay)

    def call_grading_api(self, question, reference, answer):
        """
        Interacts with the Gemini API using Constraint-Based Generation (JSON Schema).
        Forces the model to return a boolean truthiness result.
        """
        prompt = f"""
        Evaluate if the student's answer is factually correct based on the provided question and reference answer.
        
        Question: {question}
        Reference Answer: {reference}
        Student Answer: {answer}
        
        Determine the 'truthiness' of the student's response.
        """

        # Structured Output Configuration
        generation_config = {
            "response_mime_type": "application/json",
            "response_schema": {
                "type": "OBJECT",
                "properties": {
                    "is_correct": {"type": "BOOLEAN"}
                },
                "required": ["is_correct"]
            }
        }

        response = ai_model.generate_content(
            prompt,
            generation_config=generation_config
        )

        try:
            # Parse the structured JSON response
            data = json.loads(response.text)
            return data.get("is_correct", False)
        except (json.JSONDecodeError, KeyError):
            # Fallback if the AI output is malformed
            return False