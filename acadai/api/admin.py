from django.contrib import admin
from .models import Exam, Question, Choice, Submission, User

# This allows you to edit Choices directly inside the Question page
class ChoiceInline(admin.TabularInline):
    model = Choice
    extra = 4  # Provides 4 empty slots for options (A, B, C, D) by default

class QuestionAdmin(admin.ModelAdmin):
    inlines = [ChoiceInline]
    list_display = ['text', 'exam', 'question_type']
    list_filter = ['exam', 'question_type']

class ExamAdmin(admin.ModelAdmin):
    list_display = ['title', 'course', 'duration']
    search_fields = ['title', 'course']

# Registering the models to make them appear in /admin
admin.site.register(Exam, ExamAdmin)
admin.site.register(Question, QuestionAdmin)
admin.site.register(Submission)
admin.site.register(User)