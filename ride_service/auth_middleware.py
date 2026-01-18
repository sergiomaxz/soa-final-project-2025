import os
import json
from functools import wraps
from urllib.request import urlopen
from flask import request, jsonify
from jose import jwt

# Звертаємося до контейнера keycloak по внутрішній мережі docker
KEYCLOAK_REALM_URL = os.getenv("KEYCLOAK_REALM_URL", "http://keycloak:8080/realms/bike-realm")

def get_jwks():
    url = f"{KEYCLOAK_REALM_URL}/protocol/openid-connect/certs"
    with urlopen(url) as resp:
        return json.loads(resp.read())

def require_auth(scope: str | None = None):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            auth_header = request.headers.get("Authorization", "")
            if not auth_header.startswith("Bearer "):
                return jsonify({"error": "No Bearer token"}), 401

            token = auth_header.split()[1]
            try:
                jwks = get_jwks()

                if not jwks:
                    return jsonify({"error": "Auth server unavailable"}), 503

                header = jwt.get_unverified_header(token)
                rsa_key = next((k for k in jwks["keys"] if k["kid"] == header.get("kid")), None)
                if not rsa_key:
                    return jsonify({"error": "Signing key not found"}), 401

                payload = jwt.decode(token, rsa_key, algorithms=["RS256"], options={"verify_aud": False})

                # Перевірка Scope
                if scope:
                    scopes = payload.get("scope", "")
                    if scope not in scopes.split():
                        return jsonify({"error": "Insufficient Scope"}), 403

                return f(*args, **kwargs)
            except Exception as e:
                return jsonify({"error": f"Invalid Token: {str(e)}"}), 401

        return decorated
    return decorator
