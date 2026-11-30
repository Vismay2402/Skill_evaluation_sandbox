import json
import boto3
from aws_lambda_powertools import Logger, Tracer
from aws_lambda_powertools.logging import correlation_paths
from . import config, logic

logger = Logger()
tracer = Tracer()
CFG = config.load()
TABLE = boto3.resource("dynamodb").Table(CFG.table_name)
HEADERS = {"Content-Type": "application/json"}

def _error(status, code, message, context):
    body = {"error": {"code": code, "message": message, "request_id": context.aws_request_id}}
    return {"statusCode": status, "headers": HEADERS, "body": json.dumps(body)}

@logger.inject_lambda_context(correlation_id_path=correlation_paths.API_GATEWAY_REST, clear_state=True)
@tracer.capture_lambda_handler
def handler(event, context):
    order_id = (event.get("pathParameters") or {}).get("order_id", "")
    try:
        order = logic.get_order(TABLE, order_id)
    except logic.Invalid:
        return _error(400, "VALIDATION_ERROR", "order_id is invalid", context)
    except logic.NotFound:
        return _error(404, "ORDER_NOT_FOUND", f"Order {order_id} was not found", context)
    except Exception:
        logger.exception("unexpected", extra={"order_id": order_id})
        return _error(500, "INTERNAL_ERROR", "Something went wrong", context)
    return {"statusCode": 200, "headers": HEADERS, "body": json.dumps(order, default=str)}
