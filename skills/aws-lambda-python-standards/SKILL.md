---
name: aws-lambda-python-standards
description: Team standards for building AWS Lambda functions in Python - project layout, Powertools logging, error envelope, config, SQS batch handling, SAM template and tests. Use whenever creating or changing a Python Lambda, a SAM template, or a serverless handler for API Gateway, SQS, S3 or EventBridge. Do not use for non-Lambda Python scripts or other languages.
license: MIT
metadata:
  owner: platform-engineering
  version: "1.0"
---

# AWS Lambda (Python) team standards

Apply every rule below when you create or change a Python Lambda. They are not optional, even when the task
does not mention them. If a rule conflicts with an explicit user instruction, follow the user and say so.

## 1. Project layout

```
src/<service_name>/
  __init__.py
  handler.py     # thin: parse event -> call logic -> shape response. No business rules here.
  logic.py       # pure business logic. Must NOT import boto3; receives clients/data as arguments.
  config.py      # all environment variables, read once
tests/
  test_logic.py   # plain unit tests, no mocks needed
  test_handler.py # handler tests with moto
template.yaml
requirements.txt  # runtime deps
requirements-dev.txt  # pytest, moto, boto3
```

`<service_name>` is snake_case and matches `POWERTOOLS_SERVICE_NAME` in the template.

## 2. Logging and tracing

- Use `aws_lambda_powertools.Logger` and `Tracer`. Never use `print()` or the stdlib `logging` module directly.
- Decorate the handler, in this order:
  ```python
  @logger.inject_lambda_context(correlation_id_path=<path>, clear_state=True)
  @tracer.capture_lambda_handler
  def handler(event, context): ...
  ```
  For API Gateway use `correlation_id_path=correlation_paths.API_GATEWAY_REST`. For other event sources omit it.
- Log business identifiers as structured keys: `logger.info("order fetched", extra={"order_id": order_id})`.
  Never interpolate them into the message string.

## 3. Configuration

`config.py` reads every environment variable once into a frozen dataclass and fails fast:

```python
from dataclasses import dataclass
import os

@dataclass(frozen=True)
class Config:
    table_name: str

def load() -> Config:
    try:
        return Config(table_name=os.environ["TABLE_NAME"])
    except KeyError as missing:
        raise RuntimeError(f"Missing required environment variable: {missing}") from None
```

No other module reads `os.environ`.

## 4. AWS clients

Create boto3 clients and resources at module scope in `handler.py`, outside the handler function, so warm
invocations reuse them. Pass them into `logic.py` functions as arguments.

## 5. API Gateway error envelope

Every non-2xx response body has exactly this shape:

```json
{"error": {"code": "ORDER_NOT_FOUND", "message": "Order 123 was not found", "request_id": "<aws request id>"}}
```

- `code` is UPPER_SNAKE_CASE and stable (clients branch on it). `request_id` is `context.aws_request_id`.
- Validation failures return 400 with `code: "VALIDATION_ERROR"`. Unexpected exceptions return 500 with
  `code: "INTERNAL_ERROR"` and a generic message. Never return stack traces or exception text.
- Set the `Content-Type: application/json` header on every response.

## 6. SQS consumers

Use Powertools batch processing with partial failures so one bad message does not fail the batch:

```python
from aws_lambda_powertools.utilities.batch import BatchProcessor, EventType, process_partial_response
processor = BatchProcessor(event_type=EventType.SQS)

def handler(event, context):
    return process_partial_response(event=event, record_handler=record_handler, processor=processor, context=context)
```

In the template, the SQS event must set `FunctionResponseTypes: [ReportBatchItemFailures]`.

## 7. SAM template

Read [references/sam-template.md](references/sam-template.md) before writing `template.yaml`. Required in every
template:

- `Globals.Function`: `Runtime: python3.12`, `Architectures: [arm64]`, `Tracing: Active`, `Timeout` set
  explicitly, and env vars `POWERTOOLS_SERVICE_NAME` and `LOG_LEVEL`.
- An explicit `AWS::Logs::LogGroup` per function, with `RetentionInDays: 30`.
- Least privilege: use SAM policy templates (`DynamoDBReadPolicy`, `S3ReadPolicy`, `SQSPollerPolicy`, ...) scoped
  to the specific resource. Never `*` actions or `Resource: "*"` for data access.

## 8. Tests

- `pytest` only. Mock AWS with `moto`. Tests never call real AWS and never need credentials.
- `test_logic.py` covers the business rules without any mocks.
- `test_handler.py` covers at least one success path and one error path end to end.
- Set fake credentials and region in a `conftest.py` fixture (`AWS_DEFAULT_REGION=us-east-1`, dummy keys).
- Run the full suite before you finish and fix every failure.

## Definition of done

Before you report completion, confirm each of these and list them in your final message:
layout (1), Powertools logging (2), config (3), module-scope clients (4), error envelope (5, for APIs),
partial batch (6, for SQS), template rules (7), and tests passing (8).
