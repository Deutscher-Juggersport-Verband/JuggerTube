from flask import Blueprint, jsonify

api = Blueprint("api", __name__, url_prefix="/api")


@api.get("/health")
def health():
    return jsonify(status="ok")


from . import account, admin, auth, entities, videos  # noqa: E402,F401  (Routen registrieren)
