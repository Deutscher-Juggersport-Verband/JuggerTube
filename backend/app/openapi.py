"""OpenAPI-/Swagger-Dokumentation mit SpecTree (architektur.md).

Die Dokumentation wird aus den Pydantic-Modellen erzeugt. Validierung und Fehlerformat bleiben
bei den Routen selbst (skip_validation); ``doc`` ergänzt nur die Beschreibung.
"""

from flask import Flask
from spectree import Response, SecurityScheme, SecuritySchemeData, SpecTree, Tag

from .schemas.docs import ErrorResponse

spec = SpecTree(
    "flask",
    title="Juggertube API",
    version="1.0",
    description=(
        "Lesen ist offen. Schreibende Zugriffe und der Massenimport brauchen einen API-Key "
        "(`Authorization: Bearer <key>`), erzeugt von MODERATOR/ADMIN auf der Kontoseite. "
        "Ratenbegrenzung: 60 Requests/Minute pro Key; ohne Key und ohne Session "
        "30 schreibende Requests/Minute pro IP (HTTP 429 mit Retry-After). "
        "Fehler: `{\"errors\": [{\"code\", \"message\", \"field\"?}]}`."
    ),
    path="api/docs",
    annotations=False,
    security_schemes=[
        SecurityScheme(name="ApiKey", data=SecuritySchemeData(type="http", scheme="bearer")),
    ],
)

TAGS = {
    name: Tag(name=name, description=description)
    for name, description in [
        ("Videos", "Videos lesen, einreichen, bearbeiten, freigeben"),
        ("Entitäten", "Turniere, Teams, Kanäle"),
        ("Import", "Massenimport (API-Key von MODERATOR/ADMIN)"),
        ("Konto", "Eigenes Konto und API-Keys (Session)"),
        ("Anmeldung", "Registrierung, Login, Passwort (Session)"),
        ("Administration", "Nur ADMIN"),
    ]
}


def doc(tag: str, *, json=None, query=None, resp: dict | None = None, key: bool = True,
        operation_id: str | None = None):
    """Beschreibung einer Route; key=True: auch mit API-Key nutzbar."""
    codes = {f"HTTP_{code}": model for code, model in (resp or {}).items()}
    if json or query:
        codes.setdefault("HTTP_400", ErrorResponse)
    return spec.validate(
        json=json,
        query=query,
        resp=Response(**codes) if codes else None,
        tags=[TAGS[tag]],
        security=[{"ApiKey": []}, {}] if key else [{}],
        skip_validation=True,
        operation_id=operation_id,
    )


def register_openapi(app: Flask) -> None:
    spec.register(app)
