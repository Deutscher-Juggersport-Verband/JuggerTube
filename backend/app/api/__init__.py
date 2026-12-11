from flask import Blueprint, jsonify

api = Blueprint("api", __name__, url_prefix="/api")


@api.get("/health")
def health():
    return jsonify(status="ok")


from . import account, admin, api_keys, auth, bulk_import, entities, videos  # noqa: E402,F401  (Routen registrieren)
