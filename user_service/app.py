import os
import socket
from flask import Flask, jsonify
from flask_cors import CORS
from prometheus_flask_exporter import PrometheusMetrics

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.instrumentation.flask import FlaskInstrumentor

SERVICE_NAME = os.getenv("SERVICE_NAME", "user_service")
OTLP_ENDPOINT = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://jaeger:4317")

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

@app.get("/users/<user_id>")
def get_user(user_id: str):
    return jsonify({
        "id": user_id,
        "name": "Ivan Cyclist",
        "valid": True,
        "served_by": socket.gethostname()
    })

@app.get("/health")
def health():
    return jsonify({"status": "ok", "service": SERVICE_NAME})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)
