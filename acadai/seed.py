import os
import django
import uuid

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'acadai.settings')
django.setup()

from api.models import Exam, Question, Choice

def seed_data():
    print("Clearing database...")
    Choice.objects.all().delete()
    Question.objects.all().delete()
    Exam.objects.all().delete()

    # Define Categories and Exams
    data = [
        {
            "exam_title": "Biology 101: The Cell",
            "course": "Natural Sciences",
            "duration": 30,
            "questions": [
                {
                    "text": "Which organelle is known as the powerhouse of the cell?",
                    "type": "OBJ",
                    "correct": "Mitochondria",
                    "choices": ["Nucleus", "Ribosome", "Mitochondria", "Golgi Body"]
                },
                {
                    "text": "Explain the process of Osmosis in your own words.",
                    "type": "ESSAY",
                    "correct": "Grading Key: Must mention semi-permeable membrane and concentration gradients.",
                    "choices": []
                }
            ]
        },
        {
            "exam_title": "World History: The Renaissance",
            "course": "Humanities",
            "duration": 45,
            "questions": [
                {
                    "text": "In which country did the Renaissance begin?",
                    "type": "OBJ",
                    "correct": "Italy",
                    "choices": ["France", "Germany", "Italy", "Spain"]
                },
                {
                    "text": "Who painted the Mona Lisa?",
                    "type": "OBJ",
                    "correct": "Leonardo da Vinci",
                    "choices": ["Michelangelo", "Raphael", "Leonardo da Vinci", "Donatello"]
                }
            ]
        },
        {
            "exam_title": "Introduction to Python",
            "course": "Programming",
            "duration": 20,
            "questions": [
                {
                    "text": "Which of these is used to define a function in Python?",
                    "type": "OBJ",
                    "correct": "def",
                    "choices": ["function", "def", "func", "define"]
                },
                {
                    "text": "Write a short paragraph explaining why Python is considered a high-level language.",
                    "type": "ESSAY",
                    "correct": "Grading Key: Look for mention of readability and abstraction from hardware.",
                    "choices": []
                }
            ]
        }
    ]

    print("Seeding new data...")
    for item in data:
        exam = Exam.objects.create(
            title=item["exam_title"],
            course=item["course"],
            duration=item["duration"]
        )
        print(f"Created Exam: {exam.title} (ID: {exam.id})")

        for q_data in item["questions"]:
            question = Question.objects.create(
                exam=exam,
                text=q_data["text"],
                question_type=q_data["type"],
                correct_answer=q_data["correct"],
                point_value=5 if q_data["type"] == 'ESSAY' else 1
            )
            
            for choice_text in q_data["choices"]:
                Choice.objects.create(question=question, text=choice_text)

    print("\nSeeding Complete! You can now test your API.")

if __name__ == "__main__":
    seed_data()