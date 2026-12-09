from django.core.mail import send_mail
from django.conf import settings
from celery import shared_task

from .centrifugo import publish_new_answer
from .services import refresh_popular_tags, refresh_best_members
from .models import Answer

@shared_task
def update_popular_tags():
    refresh_popular_tags()


@shared_task
def update_best_members():
    refresh_best_members()


@shared_task
def notify_new_answer(question_id, answer_id):
    publish_new_answer(question_id, answer_id)

@shared_task
def send_new_answer_email(answer_id):
    answer = Answer.objects.select_related(
        "question__author"
    ).filter(pk=answer_id).first()

    if answer is None:
        return

    question = answer.question
    recipient = question.author.email

    if not recipient:
        return

    send_mail(
        subject="New answer to your question",
        message=(
            f'Your question "{question.title}" has a new answer.\n\n'
            f"{answer.text}"
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[recipient],
    )