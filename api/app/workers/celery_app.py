import time
from typing import Any

from celery import Celery
from celery.schedules import crontab
from celery.signals import task_failure, task_postrun, task_prerun, worker_init
from prometheus_client import start_http_server

from app.config import settings
from app.observability.metrics import CELERY_TASK_DURATION_SECONDS, CELERY_TASK_FAILURES_TOTAL

WORKER_METRICS_PORT = 9808

celery_app = Celery(
    "finspace",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.workers.tasks"],
)

celery_app.conf.beat_schedule = {
    "refresh-mvs-every-15min": {
        "task": "workers.refresh_materialized_views",
        "schedule": crontab(minute="*/15"),
    },
    "scan-anomalies-hourly": {
        "task": "workers.scan_all_anomalies",
        "schedule": crontab(minute="0"),
    },
}

_task_start_times: dict[str, float] = {}


@task_prerun.connect  # type: ignore[untyped-decorator]
def _record_task_start(task_id: str, **kwargs: Any) -> None:
    _task_start_times[task_id] = time.perf_counter()


@task_postrun.connect  # type: ignore[untyped-decorator]
def _record_task_duration(task_id: str, task: Any, **kwargs: Any) -> None:
    start = _task_start_times.pop(task_id, None)
    if start is not None:
        duration = time.perf_counter() - start
        CELERY_TASK_DURATION_SECONDS.labels(task_name=task.name).observe(duration)


@task_failure.connect  # type: ignore[untyped-decorator]
def _record_task_failure(sender: Any, **kwargs: Any) -> None:
    CELERY_TASK_FAILURES_TOTAL.labels(task_name=sender.name).inc()


@worker_init.connect  # type: ignore[untyped-decorator]
def _start_metrics_server(**kwargs: Any) -> None:
    # worker_init fires once in the main process before any pool (prefork or
    # solo) is created, so the metrics port is bound exactly once either way.
    start_http_server(WORKER_METRICS_PORT)
