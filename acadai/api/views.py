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
from djangomailer import sendotp


# AI Configuration
GEMINI_MODEL_ID = "gemini-2.5-flash-preview-09-2025"
# remember the API key is provided by the execution environment different from node js
x = os.environ.get("GEMINI_API_KEY")
genai.configure(api_key=x) 
ai_model = genai.GenerativeModel(GEMINI_MODEL_ID)






class RegisterView(views.APIView):
    """
    Handles user registration using the Custom UUID User model.
    Returns the user data and an Auth Token.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        username = request.data.get('username')
        password = request.data.get('password')
        email = request.data.get('email', '')
        firstname = request.data.get('firstname', '')
        lastname = request.data.get('lastname', '')

        if not username or not password:
            return Response(
                {"error": "Username and password are required"}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        if not firstname or not lastname:
            return Response(
                 {"error": "first and last names required"}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        

        if User.objects.filter(username=username).exists():
            return Response(
                {"error": "Username already taken"}, 
                status=status.HTTP_400_BAD_REQUEST
            )

        # Use create_user to ensure password hashing
        # This uses the manager of your custom api.User
        user = User.objects.create_user(
            username=username, 
            password=password, 
            email=email
        )

        sendotp(user.email)
        
        # Generate token for the new UUID-based User
        token, _ = Token.objects.get_or_create(user=user)

        return Response({
            "token": token.key,
            "user_id": str(user.id), # Explicitly cast UUID to string
            "username": user.username
        }, status=status.HTTP_201_CREATED)

class VerifyOTP(views.APIView):
    def post(self, req):
        otp = req.data.get('otp')
        isexists= OTP.objects.filter(otp= otp).exists()
        User.objects.filter()

        User.objects.get(username=req.data.get('email'))

        token, _ = Token.objects.get_or_create(user=user)

        return Response({
            "token": token.key,
            "user_id": str(user.id), # Explicitly cast UUID to string
            "username": user.username
        }, status=status.HTTP_201_CREATED)


class LoginView(ObtainAuthToken):
    """
    Standard DRF view to exchange credentials for a token.
    Updated to handle the swapped UUID User model.
    """
    def post(self, request, *args, **kwargs):
        response = super(LoginView, self).post(request, *args, **kwargs)
        # Retrieve the user via the token to access the UUID 'id' field
        token = Token.objects.get(key=response.data['token'])
        return Response({
            'token': token.key,
            'user_id': str(token.user.id),
            'username': token.user.username
        })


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