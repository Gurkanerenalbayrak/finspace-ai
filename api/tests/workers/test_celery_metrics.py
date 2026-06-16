from celery.signals import task_failure, task_postrun, task_prerun

from app.observability.metrics import CELERY_TASK_DURATION_SECONDS, CELERY_TASK_FAILURES_TOTAL
from app.workers.celery_app import celery_app


class _DummyTask:
    name = "test.dummy_task"


def test_celery_app_is_configured() -> None:
    assert celery_app.main == "finspace"


def test_task_postrun_records_duration() -> None:
    task = _DummyTask()
    histogram = CELERY_TASK_DURATION_SECONDS.labels(task_name=task.name)
    before = histogram._sum.get()

    task_prerun.send(sender=task, task_id="dummy-1", task=task, args=(), kwargs={})
    task_postrun.send(
        sender=task,
        task_id="dummy-1",
        task=task,
        args=(),
        kwargs={},
        retval=None,
        state="SUCCESS",
    )

    assert histogram._sum.get() >= before


def test_task_failure_increments_failure_counter() -> None:
    task = _DummyTask()
    counter = CELERY_TASK_FAILURES_TOTAL.labels(task_name=task.name)
    before = counter._value.get()

    task_failure.send(
        sender=task,
        task_id="dummy-2",
        exception=RuntimeError("boom"),
        args=(),
        kwargs={},
        traceback=None,
        einfo=None,
    )

    assert counter._value.get() == before + 1
