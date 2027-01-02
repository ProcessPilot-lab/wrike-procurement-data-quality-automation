
import os
import tempfile
from pathlib import Path

import requests
from dotenv import dotenv_values


# --------------------------------------------------
# 1. Configuration
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent

ENV_FILE = ROOT / ".env"

TOKEN_URL = "https://login.wrike.com/oauth2/token"

SCOPE = "Default, wsReadWrite"


# --------------------------------------------------
# 2. Atomic environment-file update
# --------------------------------------------------

def update_env_tokens(original_content, access_token, refresh_token):

    replacements = {
        "WRIKE_WRITE_ACCESS_TOKEN": access_token,
        "WRIKE_WRITE_REFRESH_TOKEN": refresh_token,
    }

    lines = original_content.splitlines()
    updated_keys = set()
    updated_lines = []

    for line in lines:
        stripped = line.strip()

        if "=" in stripped and not stripped.startswith("#"):
            key = stripped.split("=", 1)[0].strip()

            if key in replacements:
                updated_lines.append(
                    f"{key}={replacements[key]}"
                )
                updated_keys.add(key)
                continue

        updated_lines.append(line)

    for key, value in replacements.items():
        if key not in updated_keys:
            updated_lines.append(f"{key}={value}")

    return "\n".join(updated_lines) + "\n"


# --------------------------------------------------
# 3. Refresh write credentials
# --------------------------------------------------

def refresh_write_token():

    config = dotenv_values(ENV_FILE)

    client_id = config.get("WRIKE_CLIENT_ID")
    client_secret = config.get("WRIKE_CLIENT_SECRET")
    refresh_token = config.get("WRIKE_WRITE_REFRESH_TOKEN")

    if not client_id or not client_secret or not refresh_token:
        raise ValueError(
            "Missing required Wrike write OAuth configuration."
        )

    # Request replacement tokens from Wrike.

    try:
        response = requests.post(
            TOKEN_URL,
            data={
                "grant_type": "refresh_token",
                "refresh_token": refresh_token,
                "client_id": client_id,
                "client_secret": client_secret,
                "scope": SCOPE,
            },
            timeout=30,
        )

        response.raise_for_status()

    except requests.RequestException as exc:
        raise RuntimeError(
            "Wrike write-token refresh request failed."
        ) from exc

    # Validate the response before changing any credentials.

    try:
        token_data = response.json()
    except ValueError as exc:
        raise RuntimeError(
            "Wrike returned an invalid token response."
        ) from exc

    if not isinstance(token_data, dict):
        raise RuntimeError(
            "Wrike returned an invalid token response."
        )

    new_access_token = token_data.get("access_token")
    new_refresh_token = token_data.get("refresh_token")

    if not new_access_token or not new_refresh_token:
        raise RuntimeError(
            "Wrike token response did not contain both replacement tokens."
        )

    # Read the original file before making any changes.

    try:
        original_content = ENV_FILE.read_text(encoding="utf-8")

    except OSError as exc:
        raise RuntimeError(
            "Could not read the environment file."
        ) from exc

    updated_content = update_env_tokens(
        original_content,
        new_access_token,
        new_refresh_token,
    )

    # Write to a temporary file in the same directory.
    # os.replace provides an atomic replacement operation.

    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="",
            dir=ENV_FILE.parent,
            prefix=".wrike-token-",
            suffix=".tmp",
            delete=False,
        ) as temp_file:

            temp_path = Path(temp_file.name)

            temp_file.write(updated_content)
            temp_file.flush()
            os.fsync(temp_file.fileno())

        os.replace(temp_path, ENV_FILE)

    except OSError as exc:

        if temp_path and temp_path.exists():
            try:
                temp_path.unlink()
            except OSError:
                pass

        raise RuntimeError(
            "Could not safely update the Wrike write credentials."
        ) from exc

    print("Wrike write-token refresh successful.")
    print("-------------------------------------")
    print("New write access token saved.")
    print("Replacement write refresh token saved.")
    print("Read-only credentials were not changed.")
    print("Token values have not been displayed.")


# --------------------------------------------------
# 4. Direct execution
# --------------------------------------------------

if __name__ == "__main__":

    try:
        refresh_write_token()

    except (ValueError, RuntimeError) as exc:
        print(f"Token refresh failed: {exc}")
