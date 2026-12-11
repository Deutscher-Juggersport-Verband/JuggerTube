from sqlalchemy import func, select
from werkzeug.security import check_password_hash

from app.cli import DEFAULT_ACCOUNTS_FILE
from app.extensions import db
from app.models import Channel, Team, Tournament, User, UserRoleEnum, Video
from app.models import VideoCategoriesEnum, VideoStatusEnum

from .factories import make_user

ADMIN_ARGS = ["create-admin", "--username", "admin", "--email", "admin@example.org",
              "--password", "sehr-geheim-1"]


def test_create_admin(runner):
    result = runner.invoke(args=ADMIN_ARGS)

    assert result.exit_code == 0, result.output
    user = db.session.scalars(select(User)).one()
    assert user.role is UserRoleEnum.ADMIN
    assert user.email_verified_at is not None
    assert user.language == "en"
    assert check_password_hash(user.password_hash, "sehr-geheim-1")


def test_create_admin_prompts_for_input(runner):
    result = runner.invoke(
        args=["create-admin"], input="admin\nadmin@example.org\nsehr-geheim-1\nsehr-geheim-1\n"
    )
    assert result.exit_code == 0, result.output
    assert db.session.scalar(select(func.count()).select_from(User)) == 1


def test_create_admin_rejects_username_of_deleted_account(runner):
    make_user(username="admin", is_deleted=True)
    db.session.commit()

    result = runner.invoke(args=ADMIN_ARGS)

    assert result.exit_code != 0
    assert "already taken" in result.output


def test_create_admin_validates_input(runner):
    result = runner.invoke(
        args=["create-admin", "--username", "a@b", "--email", "kein-mail",
              "--password", "kurz"]
    )
    assert result.exit_code != 0
    for field in ["username", "email", "password"]:
        assert field in result.output


def test_seed_creates_example_data_once(runner):
    result = runner.invoke(args=["seed"])
    assert result.exit_code == 0, result.output

    users = db.session.scalars(select(User)).all()
    assert {u.role for u in users} == set(UserRoleEnum)
    assert all(u.email_verified_at is not None for u in users)

    videos = db.session.scalars(select(Video)).all()
    assert {v.category for v in videos} == set(VideoCategoriesEnum)
    assert {v.status for v in videos} == set(VideoStatusEnum)
    for model in (Team, Tournament, Channel):
        assert db.session.scalar(select(func.count()).select_from(model)) > 0

    counts = {m: db.session.scalar(select(func.count()).select_from(m))
              for m in (User, Team, Tournament, Channel, Video)}
    assert runner.invoke(args=["seed"]).exit_code == 0
    assert counts == {m: db.session.scalar(select(func.count()).select_from(m))
                      for m in (User, Team, Tournament, Channel, Video)}


def test_seed_accounts_match_example_file(runner):
    import json

    runner.invoke(args=["seed"])
    for account in json.loads(DEFAULT_ACCOUNTS_FILE.read_text()):
        user = db.session.scalars(select(User).where(User.username == account["username"])).one()
        assert user.role.value == account["role"]
        assert check_password_hash(user.password_hash, account["password"])


def test_delete_unverified_accounts_after_five_days(runner):
    from datetime import timedelta

    from app.models.base import utcnow

    old_unverified = make_user(created_at=utcnow() - timedelta(days=5, minutes=1))
    new_unverified = make_user(created_at=utcnow() - timedelta(days=4, hours=23))
    old_verified = make_user(created_at=utcnow() - timedelta(days=30),
                             email_verified_at=utcnow())
    db.session.commit()
    ids = (old_unverified.id, new_unverified.id, old_verified.id)

    result = runner.invoke(args=["delete-unverified-accounts"])

    assert result.exit_code == 0, result.output
    db.session.expire_all()
    remaining = set(db.session.scalars(select(User.id)).all())
    assert remaining == {ids[1], ids[2]}  # endgültig gelöscht, kein Soft Delete


def test_seed_creates_example_api_keys(app, runner):
    from app.models import ApiKey
    from app.tokens import hash_token

    runner.invoke(args=["seed"])
    runner.invoke(args=["seed"])  # idempotent
    keys = db.session.scalars(select(ApiKey)).all()
    assert len(keys) == 2
    admin_key = next(k for k in keys if k.key_hash == hash_token("jt_beispiel-admin-api-key"))
    assert admin_key.auto_approve is True and admin_key.user.username == "beispiel-admin"


def test_seed_sets_aliases(app, runner):
    runner.invoke(args=["seed"])
    team = db.session.scalars(select(Team).where(Team.name == "Rigor Mortis")).one()
    tournament = db.session.scalars(
        select(Tournament).where(Tournament.name == "Deutsche Meisterschaft", Tournament.is_deleted.is_(False))
    ).one()
    assert team.aliases == ["Rigor"]
    assert "DM" in tournament.aliases
