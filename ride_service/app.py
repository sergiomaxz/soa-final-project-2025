import os
import json
import time
import threading
import logging
import sqlite3
import pika
import requests
from flask import Flask, request, jsonify, Response
from flask_cors import CORS
from prometheus_flask_exporter import PrometheusMetrics

import db
from auth_middleware import require_auth

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.instrumentation.flask import FlaskInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor

SERVICE_NAME = os.getenv("SERVICE_NAME", "ride_service")
USER_SERVICE_URL = os.getenv("USER_SERVICE_URL", "http://user_service:5001/users/")
RABBIT_HOST = os.getenv("RABBIT_HOST", "rabbitmq")
RIDE_EVENTS_QUEUE = os.getenv("RIDE_EVENTS_QUEUE", "ride_finished_queue")
COMPENSATIONS_QUEUE = os.getenv("COMPENSATIONS_QUEUE", "ride_compensations")
OTLP_ENDPOINT = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://jaeger:4317")

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(SERVICE_NAME)

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}})  # CORS на рівні Flask (ЛР5)

# Prometheus metrics
metrics = PrometheusMetrics(app)
metrics.info("service_info", "Service info", version="1.0.0", service=SERVICE_NAME)

# OpenTelemetry tracing
resource = Resource.create({"service.name": SERVICE_NAME})
provider = TracerProvider(resource=resource)
provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=OTLP_ENDPOINT, insecure=True)))
trace.set_tracer_provider(provider)
FlaskInstrumentor().instrument_app(app)
RequestsInstrumentor().instrument()

db.init_db()

def _rabbit_channel():
    conn = pika.BlockingConnection(pika.ConnectionParameters(host=RABBIT_HOST))
    ch = conn.channel()
    ch.queue_declare(queue=RIDE_EVENTS_QUEUE, durable=True)
    ch.queue_declare(queue=COMPENSATIONS_QUEUE, durable=True)
    return conn, ch

def outbox_relay():
    while True:
        try:
            conn = sqlite3.connect("rides.db")
            c = conn.cursor()
            c.execute("SELECT id, event_type, payload FROM outbox WHERE published = 0")
            events = c.fetchall()

            if events:
                mq_conn, ch = _rabbit_channel()
                for evt_id, evt_type, payload in events:
                    message = json.dumps({"type": evt_type, "data": json.loads(payload)})
                    ch.basic_publish(exchange="", routing_key=RIDE_EVENTS_QUEUE, body=message)
                    c.execute("UPDATE outbox SET published = 1 WHERE id = ?", (evt_id,))
                    logger.info(f"[OutboxRelay] Published outbox event id={evt_id} to RabbitMQ")

                mq_conn.close()
                conn.commit()

            conn.close()
        except Exception as e:
            logger.error(f"[OutboxRelay] Error: {e}")
        time.sleep(2)

def compensation_listener():
    while True:
        try:
            mq_conn, ch = _rabbit_channel()

            def callback(_ch, _method, _props, body: bytes):
                msg = json.loads(body)
                ride_id = msg.get("ride_id")
                reason = msg.get("reason", "unknown")
                logger.warning(f"[SAGA] Compensation requested for ride_id={ride_id}, reason={reason}")
                db.compensate_ride(ride_id, reason)

            ch.basic_consume(queue=COMPENSATIONS_QUEUE, on_message_callback=callback, auto_ack=True)
            logger.info("[SAGA] Listening for compensations...")
            ch.start_consuming()
        except Exception as e:
            logger.error(f"[SAGA] Listener error: {e}")
        time.sleep(3)

@app.post("/create_ride")
@require_auth(scope="ride:write")   # <--- АВТНЕТИФІКАЦІЯ НА ЕНДПОІНТ (ЛР5)
def create_ride():
    data = request.json or {}
    ride_id = data.get("ride_id")
    user_id = int(data.get("user_id", 0))
    km = float(data.get("distance_km", 0.0))

    if not ride_id:
        return jsonify({"error": "ride_id required"}), 400

    db.create_ride(ride_id, user_id, km)
    return jsonify({"status": "Created", "ride_id": ride_id})

@app.post("/finish_ride")
@require_auth(scope="ride:write")   # <--- АВТНЕТИФІКАЦІЯ НА ЕНДПОІНТ (ЛР5)
def finish_ride():
    data = request.json or {}
    ride_id = data.get("ride_id")
    user_id = int(data.get("user_id", -1))
    distance_km = float(data.get("distance_km", 0.0))

    if not ride_id:
        return jsonify({"error": "ride_id required"}), 400

    # ЛР2: sync call to user_service (service discovery via docker DNS)
    try:
        user_resp = requests.get(USER_SERVICE_URL + str(user_id), timeout=2.5)
        if user_resp.status_code != 200:
            return jsonify({"error": "User not found"}), 404
        user_info = user_resp.json()
    except Exception:
        return jsonify({"error": "User Service unavailable"}), 503

    # Optional: симуляція помилки в analytics (для демонстрації SAGA)
    simulate_error = bool(data.get("simulate_error", False))

    payload = {
        "ride_id": ride_id,
        "user_id": user_id,
        "distance_km": distance_km,
        "simulate_error": simulate_error,
        "points_count": data.get("points_count", None),
    }

    # ЛР3: transactional outbox
    ok = db.finish_ride_transaction(ride_id, json.dumps(payload))
    if not ok:
        return jsonify({"error": "DB transaction failed"}), 500

    return jsonify({
        "status": "Accepted",
        "saga_state": "PENDING_ANALYSIS",
        "user_verified_by": user_info.get("served_by")
    })

@app.get("/health")
def health():
    return jsonify({"status": "ok", "service": SERVICE_NAME})

# Wait for RabbitMQ starting up
time.sleep(30)

# Background workers
threading.Thread(target=outbox_relay, daemon=True).start()
threading.Thread(target=compensation_listener, daemon=True).start()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5002)
