import os
import json
import uuid

from datetime import datetime, timezone

import pika


EXCHANGE = "shop.events"
QUEUE = "orders.audit"
ROUTING_KEY = "order.created"


def publish_order_created(order):
    event = {
        "event_id": str(uuid.uuid4()),
        "event_type": "order.created",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "data": {
            "order_id": order.public_id,
            "total_cents": order.total_cents,
        },
    }

    connection = pika.BlockingConnection(
        pika.URLParameters(os.environ["RABBITMQ_URL"])
    )

    try:
        channel = connection.channel()

        channel.exchange_declare(
            exchange=EXCHANGE,
            exchange_type="topic",
            durable=True,
        )

        channel.queue_declare(
            queue=QUEUE,
            durable=True,
        )

        channel.queue_bind(
            exchange=EXCHANGE,
            queue=QUEUE,
            routing_key=ROUTING_KEY,
        )

        channel.confirm_delivery()

        channel.basic_publish(
            exchange=EXCHANGE,
            routing_key=ROUTING_KEY,
            body=json.dumps(event).encode("utf-8"),
            # TODO: добавить mandatory
            # mandatory=True,
            properties=pika.BasicProperties(
                content_type="application/json",
                delivery_mode=pika.DeliveryMode.Persistent,
            ),
        )

    finally:
        connection.close()
