import json, os, boto3
def lambda_handler(event, context):
    table = boto3.resource("dynamodb").Table(os.environ["TABLE"])
    print("getting", event)
    try:
        item = table.get_item(Key={"id": event["pathParameters"]["order_id"]}).get("Item")
    except Exception as e:
        return {"statusCode": 500, "body": json.dumps({"message": str(e)})}
    if not item:
        return {"statusCode": 404, "body": json.dumps({"message": "not found"})}
    return {"statusCode": 200, "body": json.dumps(item)}
