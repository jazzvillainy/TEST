from django.urls import path
from .views import (
    RegisterView, 
    LoginView, 
    ExamListView, 
    ExamDetailView, 
    SubmitExamView,
    SubmissionDetailView,
    VerifyOTP
)

urlpatterns = [
    # --- Authentication Routes ---
    # Register a new user and receive a token
    # Exchange email/password for an Auth Token
    # To see ALL seeded exams in one list
    # To see specific exam details (using UUID)
    # To submit answers for grading (using UUID)

    path('auth/register/', RegisterView.as_view(), name='auth-register'),
    
    path('auth/login/', LoginView.as_view(), name='auth-login'),

    path('exams/', ExamListView.as_view(), name='exam-list'),
    
    path('exams/<uuid:pk>/', ExamDetailView.as_view(), name='exam-detail'),
    
    path('exams/<uuid:exam_id>/submit/', SubmitExamView.as_view(), name='exam-submit'),

    path('submissions/<uuid:pk>/', SubmissionDetailView.as_view(), name='submission-detail'),
    
    path('auth/register/verify/', VerifyOTP.as_view(), name='email-verification')

]