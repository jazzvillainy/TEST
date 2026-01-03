from django.urls import path
from .views import ExamListView, ExamDetailView, SubmitExamView

urlpatterns = [
    # To see ALL seeded exams in one list
    path('exams/', ExamListView.as_view(), name='exam-list'),
    
    # To see specific exam details (must use uuid)
    path('exams/<uuid:pk>/', ExamDetailView.as_view(), name='exam-detail'),
    
    # To submit answers (must use uuid)
    path('exams/<uuid:exam_id>/submit/', SubmitExamView.as_view(), name='exam-submit'),
]