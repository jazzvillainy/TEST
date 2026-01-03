from rest_framework import generics, status, views
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from .models import Exam, Question, Submission
from .serializers import ExamSerializer, SubmissionSerializer


class ExamListView(generics.ListAPIView):
    """
    Returns a list of all available Exams.
    Tested at: /api/exams/
    """
    queryset = Exam.objects.all()
    serializer_class = ExamSerializer

class ExamDetailView(generics.RetrieveAPIView):
    """
    Returns a single Exam with all its nested Questions and Choices.
    Tested at: /api/exams/<id>/
    """
    queryset = Exam.objects.all()
    serializer_class = ExamSerializer


class SubmitExamView(views.APIView):
    """
    Handles the submission of a student's answers and grades them.
    Tested at: /api/exams/<id>/submit/
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, exam_id):
        try:
            exam = Exam.objects.get(id=exam_id)
        except Exam.DoesNotExist:
            return Response({"error": "Exam not found"}, status=status.HTTP_404_NOT_FOUND)

        # Expected format from student: {"10": "Paris", "11": "4"} 
        # (Where 10 and 11 are Question IDs)
        student_answers = request.data.get('answers', {})
        total_score = 0
        total_possible = 0

        questions = exam.questions.all()
        
        for question in questions:
            total_possible += question.point_value
            # We get the student's answer using the Question ID as the key
            student_answer = student_answers.get(str(question.id))

            # Automated grading for Objective questions
            if question.question_type == 'OBJ':
                # Conventional check: Compare strings exactly
                if student_answer and str(student_answer).strip() == str(question.correct_answer).strip():
                    total_score += question.point_value
            
            # Note: ESSAY questions usually require manual grading later.
            # They contribute to total_possible but start with 0 score here.

        # Calculate percentage
        final_grade = (total_score / total_possible) * 100 if total_possible > 0 else 0

        # Save to database using the Serializer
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
            "submission_id": submission.id
        }, status=status.HTTP_201_CREATED)