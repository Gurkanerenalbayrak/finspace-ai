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

AI_CALLS_TOTAL = Counter(
    "ai_calls_total",
    "Number of Anthropic API calls",
    ["model", "status"],
)

AI_TOKENS_TOTAL = Counter(
    "ai_tokens_total",
    "Anthropic API token usage",
    ["model", "direction"],
)

AI_REQUEST_DURATION = Histogram(
    "ai_request_duration_seconds",
    "Anthropic API request latency in seconds",
    ["model"],
)

AI_TOOL_CALLS_TOTAL = Counter(
    "ai_tool_calls_total",
    "Number of AI tool invocations",
    ["tool_name", "status"],
)
