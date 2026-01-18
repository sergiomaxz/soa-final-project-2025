import os
import time
import json
import threading
import logging
import pika
from flask import Flask, jsonify
from prometheus_flask_exporter import PrometheusMetrics

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.instrumentation.flask import FlaskInstrumentor

SERVICE_NAME = os.getenv("SERVICE_NAME", "analytics_service")
RABBIT_HOST = os.getenv("RABBIT_HOST", "rabbitmq")
RIDE_EVENTS_QUEUE = os.getenv("RIDE_EVENTS_QUEUE", "ride_finished_queue")
COMPENSATIONS_QUEUE = os.getenv("COMPENSATIONS_QUEUE", "ride_compensations")
OTLP_ENDPOINT = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://jaeger:4317")

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(SERVICE_NAME)

app = Flask(__name__)

# Prometheus metrics
metrics = PrometheusMetrics(app)
metrics.info("service_info", "Service info", version="1.0.0", service=SERVICE_NAME)

# OpenTelemetry tracing
resource = Resource.create({"service.name": SERVICE_NAME})
provider = TracerProvider(resource=resource)
provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=OTLP_ENDPOINT, insecure=True)))
trace.set_tracer_provider(provider)
FlaskInstrumentor().instrument_app(app)

def send_compensation(ride_id: str, reason: str):
    conn = pika.BlockingConnection(pika.ConnectionParameters(host=RABBIT_HOST))
    ch = conn.channel()
    ch.queue_declare(queue=COMPENSATIONS_QUEUE, durable=True)
    msg = json.dumps({"ride_id": ride_id, "reason": reason})
    ch.basic_publish(exchange="", routing_key=COMPENSATIONS_QUEUE, body=msg)
    conn.close()
    logger.warning(f"[Analytics] Sent COMPENSATION request for ride_id={ride_id}")

def consume_events():
    time.sleep(30)
    conn = pika.BlockingConnection(pika.ConnectionParameters(host=RABBIT_HOST))
    ch = conn.channel()
    ch.queue_declare(queue=RIDE_EVENTS_QUEUE, durable=True)

    def callback(_ch, _method, _props, body: bytes):
        try:
            msg = json.loads(body)
            event_type = msg.get("type")
            data = msg.get("data", {})

            if event_type != "ride.finished":
                return

            ride_id = data.get("ride_id")
            simulate_error = bool(data.get("simulate_error", False))

            logger.info(f"[Analytics] Processing ride_id={ride_id}")
            time.sleep(2)

            if simulate_error:
                logger.error(f"[Analytics] Analytics failed for ride_id={ride_id} (Simulated)")
                send_compensation(ride_id, "Analytics Validation Failed")
            else:
                logger.info(f"[Analytics] Success for ride_id={ride_id}")

        except Exception as e:
            logger.error(f"[Analytics] Error processing message: {e}")

    ch.basic_consume(queue=RIDE_EVENTS_QUEUE, on_message_callback=callback, auto_ack=True)
    logger.info("[Analytics] Waiting for events...")
    ch.start_consuming()

@app.get("/health")
def health():
    return jsonify({"status": "ok", "service": SERVICE_NAME})

threading.Thread(target=consume_events, daemon=True).start()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5003)
