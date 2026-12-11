"""Kontoseite: eigene Daten, E-Mail/Passwort ändern, Account löschen, Profilbild."""

from flask import jsonify, make_response, request, send_from_directory

from ..auth import clear_cookie, current_user, end_all_sessions, login_required
from ..errors import ApiError
from ..extensions import db
from ..mail import VERIFY_EMAIL_PATH, link, send_template
from ..models import UserRoleEnum
from ..pictures import delete_picture, picture_dir, save_picture
from ..schemas import (
    AccountUpdateInput,
    CurrentPasswordInput,
    EmailChangeInput,
    PasswordChangeInput,
    ValidationFailed,
    validate,
)
from ..users import (
    active_admin_count,
    hash_password,
    json_body,
    password_matches,
    raise_if_taken,
    start_email_verification,
    taken_fields,
    wrong_password,
)
from ..openapi import doc
from ..schemas.user import AccountUpdateInput, CurrentPasswordInput, EmailChangeInput, PasswordChangeInput
from . import api
from .serializers import user_json


@api.get("/account")
@doc("Konto", key=False)
@login_required
def get_account():
    return jsonify(user=user_json(current_user()))


@api.patch("/account")
@doc("Konto", json=AccountUpdateInput, key=False)
@login_required
def update_account():
    user = current_user()
    body = json_body()
    data = validate(AccountUpdateInput, body)
    sent = data.model_fields_set

    if "username" in sent:
        if data.username is None:
            raise ValidationFailed([{"field": "username", "code": "missing",
                                     "message": "Field required"}])
        raise_if_taken(taken_fields(username=data.username, exclude=user))
        user.username = data.username
    if "language" in sent:
        if data.language is None:
            raise ValidationFailed([{"field": "language", "code": "missing",
                                     "message": "Field required"}])
        user.language = data.language
    if "name" in sent:
        user.name = data.name
    db.session.commit()
    return jsonify(user=user_json(user))


@api.post("/account/email")
@doc("Konto", json=EmailChangeInput, key=False)
@login_required
def change_email():
    """Neue Adresse kommt nach pending_email und wird per Mail (24 h) bestätigt."""
    user = current_user()
    data = validate(EmailChangeInput, json_body())
    if not password_matches(user, data.current_password):
        raise wrong_password()
    if data.email == user.email:
        raise ValidationFailed([{"field": "email", "code": "unchanged",
                                 "message": "This is already your email address"}])
    raise_if_taken(taken_fields(email=data.email, exclude=user))

    user.pending_email = data.email
    token = start_email_verification(user)
    db.session.commit()
    send_template("verify_email", data.email, user.language, user.username,
                  link(VERIFY_EMAIL_PATH, token))
    return jsonify(user=user_json(user))


@api.post("/account/password")
@doc("Konto", json=PasswordChangeInput, key=False)
@login_required
def change_password():
    user = current_user()
    data = validate(PasswordChangeInput, json_body())
    if not password_matches(user, data.current_password):
        raise wrong_password()
    user.password_hash = hash_password(data.new_password)
    db.session.commit()
    return jsonify(status="ok")


@api.delete("/account")
@doc("Konto", json=CurrentPasswordInput, key=False)
@login_required
def delete_account():
    """Soft Delete; username/email bleiben belegt; der letzte ADMIN kann sich nicht löschen."""
    user = current_user()
    data = validate(CurrentPasswordInput, json_body())
    if not password_matches(user, data.current_password):
        raise wrong_password()
    if user.role is UserRoleEnum.ADMIN and active_admin_count() <= 1:
        raise ApiError(409, "last_admin", "The last admin cannot delete their account")

    user.is_deleted = True
    end_all_sessions(user)
    db.session.commit()
    response = make_response("", 204)
    clear_cookie(response)
    return response


@api.put("/account/picture")
@doc("Konto", key=False)
@login_required
def upload_picture():
    user = current_user()
    filename = save_picture(request.files.get("picture"))
    old = user.picture
    user.picture = filename
    db.session.commit()
    delete_picture(old)
    return jsonify(user=user_json(user))


@api.delete("/account/picture")
@doc("Konto", key=False)
@login_required
def remove_picture():
    user = current_user()
    old = user.picture
    user.picture = None
    db.session.commit()
    delete_picture(old)
    return jsonify(user=user_json(user))


@api.get("/pictures/<path:filename>")
def picture(filename: str):
    return send_from_directory(picture_dir(), filename, max_age=60 * 60 * 24 * 365)
