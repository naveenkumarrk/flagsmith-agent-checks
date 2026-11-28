"""Create an isolated local Flagsmith playground without printing credentials."""

import json
import os
import secrets
import shlex
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
LOCAL = ROOT / ".local"
BASE_URL = "http://localhost:8000"
CREDENTIALS = LOCAL / "credentials.json"
FLAG_NAME = "lead_agent_config"
INITIAL_CONFIG = {
    "model": "demo-current",
    "prompt": "Find all repository files relevant to the question.",
    "revision": 1,
}


def save_private(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.parent.chmod(0o700)
    # Create private before writing; do not briefly expose secrets through the umask.
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w") as stream:
        stream.write(value)
    path.chmod(0o600)


def request(path, method="GET", body=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Token {token}"
    payload = json.dumps(body).encode() if body is not None else None
    try:
        with urlopen(
            Request(BASE_URL + path, data=payload, headers=headers, method=method),
            timeout=30,
        ) as response:
            data = response.read()
            return json.loads(data) if data else None
    except HTTPError as error:
        # Response bodies may echo secrets. Leave them out of terminal output.
        raise RuntimeError(f"Flagsmith returned HTTP {error.code}: {method} {path}") from None


def items(value):
    return value["results"] if isinstance(value, dict) else value


def main():
    LOCAL.mkdir(exist_ok=True)
    LOCAL.chmod(0o700)
    version = request("/version/")
    if CREDENTIALS.exists():
        credentials = json.loads(CREDENTIALS.read_text())
    else:
        if version.get("self_hosted_data", {}).get("has_users", True):
            raise RuntimeError(
                "An account already exists. This bootstrap will not modify it. "
                "Use your existing account to configure the demo."
            )
        credentials = {
            "email": "admin@example.com",
            "password": secrets.token_urlsafe(32),
        }
        save_private(CREDENTIALS, json.dumps(credentials, indent=2) + "\n")

    if not version.get("self_hosted_data", {}).get("has_users", True):
        auth = request(
            "/api/v1/auth/users/",
            "POST",
            {
                **credentials,
                "re_password": credentials["password"],
                "first_name": "Naveen",
                "last_name": "Admin",
                "superuser": True,
            },
        )
    else:
        auth = request("/api/v1/auth/login/", "POST", credentials)
    token = auth["key"]

    def api(path, method="GET", body=None):
        return request("/api/v1" + path, method, body, token)

    organisations = items(api("/organisations/"))
    organisation = next((o for o in organisations if o["name"] == "Naveen Labs"), None)
    if organisation is None:
        organisation = api("/organisations/", "POST", {"name": "Naveen Labs"})
    organisation_id = organisation["id"]

    projects = items(api("/projects/"))
    project = next(
        (
            p
            for p in projects
            if p["name"] == "Agent Release Checks" and p["organisation"] == organisation_id
        ),
        None,
    )
    if project is None:
        project = api(
            "/projects/", "POST", {"name": "Agent Release Checks", "organisation": organisation_id}
        )
    project_id = project["id"]

    environments = items(api(f"/environments/?project={project_id}"))
    selected = {}
    for name in ("Development", "Production"):
        environment = next((e for e in environments if e["name"] == name), None)
        if environment is None:
            environment = api("/environments/", "POST", {"name": name, "project": project_id})
        selected[name] = environment
        if version.get("experimentation_enabled"):
            path = f"/environments/{environment['api_key']}/warehouse-connections/"
            if not items(api(path)):
                api(
                    path,
                    "POST",
                    {"warehouse_type": "postgres", "config": {"source": "flagsmith_database"}},
                )

    features_path = f"/projects/{project_id}/features/"
    feature = next((f for f in items(api(features_path)) if f["name"] == FLAG_NAME), None)
    if feature is None:
        feature = api(
            features_path,
            "POST",
            {
                "name": FLAG_NAME,
                "description": "Local demo agent configuration. Release enforcement is not implemented yet.",
                "type": "STANDARD",
                "default_enabled": True,
                "initial_value": json.dumps(INITIAL_CONFIG),
            },
        )

    cli_file = LOCAL / "flagsmith.env"
    if not cli_file.exists():
        master = api(
            f"/organisations/{organisation_id}/master-api-keys/",
            "POST",
            {"name": "Local release-check CLI", "is_admin": True},
        )
        save_private(
            cli_file,
            f"export FLAGSMITH_API_URL={BASE_URL}\n"
            f"export FLAGSMITH_API_KEY_localhost_8000={shlex.quote(master['key'])}\n",
        )

    save_private(
        LOCAL / "playground.json",
        json.dumps(
            {
                "api_url": BASE_URL,
                "organisation_id": organisation_id,
                "project_id": project_id,
                "feature_id": feature["id"],
                "flag": FLAG_NAME,
                "environments": {
                    name: {"id": e["id"], "key": e["api_key"]} for name, e in selected.items()
                },
            },
            indent=2,
        )
        + "\n",
    )
    print(f"Dashboard: {BASE_URL}")
    print("Organisation: Naveen Labs; project: Agent Release Checks")
    print("Environments: Development and Production")
    print(f"First flag: {FLAG_NAME}")
    print(f"Local login details: {CREDENTIALS} (owner access only)")
    print(f"CLI credentials: source {cli_file}")
    print("Re-running bootstrap reuses existing resources and preserves flag edits.")


if __name__ == "__main__":
    main()
