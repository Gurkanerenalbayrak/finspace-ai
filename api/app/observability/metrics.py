from prometheus_client import Counter, Histogram

HTTP_REQUEST_DURATION_SECONDS = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "path", "status_code"],
)

IMPORT_BATCHES_TOTAL = Counter(
    "import_batches_total",
    "Number of processed import batches by source and final status",
    ["source", "status"],
)

CELERY_TASK_DURATION_SECONDS = Histogram(
    "celery_task_duration_seconds",
    "Celery task execution time in seconds",
    ["task_name"],
)

CELERY_TASK_FAILURES_TOTAL = Counter(
    "celery_task_failures_total",
    "Number of Celery task executions that raised an exception",
    ["task_name"],
)
