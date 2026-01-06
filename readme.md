You may need manually pass the model key for llm intergration and also the Google Apps password for otp verification feature.

within the settings.py you should hardcode the google apps password for otp verification, but only for development purposes.

python manage.py runserver - should get the server running.
python seed.py - should populate the db with fake questions store.

this guide outlines the Conventional Workflow for setting up and running the AcadAI application effectively, utilizing Pipenv for dependency management and a custom email-based authentication schema.

# Install Pipenv if you haven't already

pip install pipenv

# Install dependencies and create virtual environment

pipenv install django djangorestframework django-dotenv google-generativeai

# Activate the virtual environment shell

pipenv shell

To avoid manually creating exams every time you reset the database, run the Data Seeder script. This script initializes the database with sample Biology and Python exams.

python seed.py

link to the postman
https://documenter.getpostman.com/view/37414459/2sBXVcntbW
