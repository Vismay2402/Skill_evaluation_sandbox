import re
ORDER_ID = re.compile(r"^[A-Za-z0-9-]{1,64}$")

class NotFound(Exception): ...
class Invalid(Exception): ...

def get_order(table, order_id):
    if not order_id or not ORDER_ID.match(order_id):
        raise Invalid(order_id)
    item = table.get_item(Key={"order_id": order_id}).get("Item")
    if not item:
        raise NotFound(order_id)
    return item
