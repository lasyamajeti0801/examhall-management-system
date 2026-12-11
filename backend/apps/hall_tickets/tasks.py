from celery import shared_task
from apps.examinations.models import Examination
from .services import issue_hall_tickets_for_examination


@shared_task
def generate_hall_tickets_task(examination_id: str):
    exam = Examination.objects.get(id=examination_id)
    return issue_hall_tickets_for_examination(exam)
