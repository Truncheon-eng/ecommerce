import os
import json
import pika

def main():
    connection = pika.BlockingConnection(
        pika.URLParameters(os.environ["RABBITMQ_URL"])
    )

    # TODO: подумать над использованием переменных, которые были объвлены
    # в рамках consumer-а
    channel = connection.channel()
    channel.exchange_declare(
        exchange="shop.events",
        exchange_type="topic",
        durable=True,
    )

    channel.queue_declare(
        queue="orders.audit",
        durable=True
    )

    channel.queue_bind(
        exchange="shop.events",
        queue="orders.audit",
        routing_key="order.created",
    )

    channel.basic_qos(prefetch_count=1)

    def callback(ch, method, properties, body):
        event = json.loads(body)

        print(
            f"[EVENT] {event['event_type']}: "
            f"order_id={event['data']['order_id']}",
            flush=True,
        )

        ch.basic_ack(delivery_tag=method.delivery_tag)

    channel.basic_consume(
        queue="orders.audit",
        on_message_callback=callback,
        auto_ack=False
    )

    print("Waiting for order events...", flush=True)

    channel.start_consuming()


if __name__ == "__main__":
    main()
