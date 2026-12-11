from celery import shared_task
from django.core.cache import cache
from apps.examinations.models import ExamSession
from .engine import execute_seating_allocation


@shared_task(bind=True)
def run_seating_optimization_task(self, session_id: str, strategy: str = "ortools_cpsat", weights=None, seed: int = 42):
    lock_key = f"opt_lock_{session_id}"
    if not cache.add(lock_key, "1", timeout=300):
        return {"status": "SKIPPED", "reason": "Optimization job already running for this session."}
    try:
        session = ExamSession.objects.get(id=session_id)
        run = execute_seating_allocation(session=session, strategy=strategy, weights=weights, seed=seed)
        return {"run_id": str(run.id), "status": run.status, "allocated": run.allocated_count}
    finally:
        cache.delete(lock_key)
