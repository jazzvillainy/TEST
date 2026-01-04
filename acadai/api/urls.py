from django.urls import path
from .views import (
    RegisterView, 
    LoginView, 
    ExamListView, 
    ExamDetailView, 
    SubmitExamView,
    SubmissionDetailView
)

urlpatterns = [
    # --- Authentication Routes ---
    # Register a new user and receive a token
    path('auth/register/', RegisterView.as_view(), name='auth-register'),
    
    # Exchange username/password for an Auth Token
    path('auth/login/', LoginView.as_view(), name='auth-login'),

    # --- Exam Assessment Routes ---
    # To see ALL seeded exams in one list
    path('exams/', ExamListView.as_view(), name='exam-list'),
    
    # To see specific exam details (using UUID)
    path('exams/<uuid:pk>/', ExamDetailView.as_view(), name='exam-detail'),
    
    # To submit answers for grading (using UUID)
    path('exams/<uuid:exam_id>/submit/', SubmitExamView.as_view(), name='exam-submit'),

    path('submissions/<uuid:pk>/', SubmissionDetailView.as_view(), name='submission-detail'),

]