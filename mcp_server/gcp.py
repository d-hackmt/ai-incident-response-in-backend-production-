"""A tiny helper to ask Google Cloud questions (logs, metrics, service health).

Who is asking? On Cloud Run, the service runs as its own "robot account"
(a service account) that is only allowed to READ. On your laptop, it uses
your own login from `gcloud auth application-default login`.
No passwords or keys are written in the code.
"""

import os

import google.auth
from google.auth.transport.requests import AuthorizedSession

_creds, _default_project = google.auth.default(
    scopes=["https://www.googleapis.com/auth/cloud-platform"]
)
PROJECT = os.getenv("PROJECT_ID") or _default_project
REGION = os.getenv("REGION", "us-central1")
_session = AuthorizedSession(_creds)


def get(url: str, **params) -> dict:
    resp = _session.get(url, params=params, timeout=20)
    resp.raise_for_status()
    return resp.json()


def post(url: str, body: dict) -> dict:
    resp = _session.post(url, json=body, timeout=20)
    resp.raise_for_status()
    return resp.json()
