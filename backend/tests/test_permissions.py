import pytest
from flask import Blueprint, jsonify

from app import create_app
from app.auth import admin_required, login_required, moderator_required
from app.models import UserRoleEnum

from .factories import login, make_account

bp = Blueprint("perm_test", __name__, url_prefix="/api/_test")


@bp.get("/user")
@login_required
def user_view():
    return jsonify(ok=True)


@bp.get("/moderator")
@moderator_required
def moderator_view():
    return jsonify(ok=True)


@bp.get("/admin")
@admin_required
def admin_view():
    return jsonify(ok=True)


@pytest.fixture(scope="module")
def perm_app(app):
    """Eigene App-Instanz (gleiche Test-DB), damit sich Test-Routen registrieren lassen."""
    perm_app = create_app(dict(app.config))
    perm_app.register_blueprint(bp)
    return perm_app


@pytest.fixture
def client(perm_app):
    return perm_app.test_client()


@pytest.mark.parametrize(
    "role, expected",
    [
        (None, {"user": 401, "moderator": 401, "admin": 401}),
        (UserRoleEnum.USER, {"user": 200, "moderator": 403, "admin": 403}),
        (UserRoleEnum.MODERATOR, {"user": 200, "moderator": 200, "admin": 403}),
        (UserRoleEnum.ADMIN, {"user": 200, "moderator": 200, "admin": 200}),
    ],
    ids=["guest", "user", "moderator", "admin"],
)
def test_role_checks(client, role, expected):
    if role is not None:
        login(client, make_account(role=role))
    for route, status in expected.items():
        assert client.get(f"/api/_test/{route}").status_code == status, route
