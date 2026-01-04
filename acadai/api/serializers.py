from rest_framework import serializers
from .models import Exam, Question, Choice, Submission

class ChoiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Choice
        fields = ['id', 'text']

class QuestionSerializer(serializers.ModelSerializer):
    # This nests the choices inside the question object
    choices = ChoiceSerializer(many=True, read_only=True)

    class Meta:
        model = Question
        fields = ['id', 'text', 'question_type', 'choices', 'point_value']

class ExamSerializer(serializers.ModelSerializer):
    questions = QuestionSerializer(many=True, read_only=True)

    class Meta:
        model = Exam
        fields = ['id', 'title', 'course', 'duration', 'metadata', 'questions']

class SubmissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Submission
        fields = ['id', 'student', 'exam', 'submitted_answers', 'grade', 'timestamp']
        read_only_fields = ['grade', 'student']


class SubmissionDetailSerializer(serializers.ModelSerializer):
    """
    CONVENTIONAL: A detailed serializer for viewing results.
    It nests the Exam data so the frontend can show the title and questions alongside the grade.
    """
    # exam = ExamSerializer(read_only=True)
    
    class Meta:
        model = Submission
        fields = ['id', 'exam', 'submitted_answers', 'grade', 'timestamp']