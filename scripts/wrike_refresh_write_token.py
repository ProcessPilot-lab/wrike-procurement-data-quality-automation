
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


# --------------------------------------------------
# 2. Refresh write credentials
# --------------------------------------------------

def refresh_write_token():

    config = dotenv_values(ENV_FILE)

    client_id = config.get("WRIKE_CLIENT_ID")
    client_secret = config.get("WRIKE_CLIENT_SECRET")
    refresh_token = config.get("WRIKE_WRITE_REFRESH_TOKEN")

    missing = []

    if not client_id:
        missing.append("WRIKE_CLIENT_ID")

    if not client_secret:
        missing.append("WRIKE_CLIENT_SECRET")

    if not refresh_token:
        missing.append("WRIKE_WRITE_REFRESH_TOKEN")

    if missing:
        raise ValueError(
            "Missing configuration in .env: "
            + ", ".join(missing)
        )

    payload = {
        "client_id": client_id,
        "client_secret": client_secret,
        "grant_type": "refresh_token",
        "refresh_token": refresh_token,
        "scope": "Default, wsReadWrite",
    }

    try:
        response = requests.post(
            TOKEN_URL,
            data=payload,
            timeout=30,
        )
        response.raise_for_status()

    except requests.RequestException:
        status = (
            response.status_code
            if "response" in locals()
            else "unavailable"
        )

        raise RuntimeError(
            f"Wrike token refresh failed. HTTP status: {status}."
        ) from None

    try:
        token_data = response.json()
    except ValueError:
        raise RuntimeError(
            "Wrike returned an invalid token response."
        ) from None

    if not isinstance(token_data, dict):
        raise RuntimeError(
            "Wrike returned an unexpected token response."
        )

    new_access_token = token_data.get("access_token")
    new_refresh_token = token_data.get("refresh_token")

    if not new_access_token or not new_refresh_token:
        raise RuntimeError(
            "Incomplete token response. Existing credentials "
            "have not been changed."
        )

    # --------------------------------------------------
    # 3. Prepare updated environment file
    # --------------------------------------------------

    original_content = ENV_FILE.read_text(encoding="utf-8")

    values = {
        "WRIKE_WRITE_ACCESS_TOKEN": new_access_token,
        "WRIKE_WRITE_REFRESH_TOKEN": new_refresh_token,
    }

    updated_content = original_content

    for key, value in values.items():

        lines = updated_content.splitlines()
        matching_line = False
        new_lines = []

        for line in lines:

            if line.startswith(f"{key}="):
                new_lines.append(f'{key}="{value}"')
                matching_line = True
            else:
                new_lines.append(line)

        if not matching_line:
            new_lines.append(f'{key}="{value}"')

        updated_content = "\n".join(new_lines) + "\n"

    # --------------------------------------------------
    # 4. Write temporary file and replace .env
    # --------------------------------------------------

    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=ROOT,
            prefix=".env.",
            suffix=".tmp",
            delete=False,
        ) as temp_file:

            temp_path = Path(temp_file.name)
            temp_file.write(updated_content)
            temp_file.flush()
            os.fsync(temp_file.fileno())

        os.replace(temp_path, ENV_FILE)

    except OSError:
        if temp_path and temp_path.exists():
            temp_path.unlink()

        raise RuntimeError(
            "Could not safely update .env. "
            "Check file permissions and try again."
        ) from None

    # --------------------------------------------------
    # 5. Confirmation
    # --------------------------------------------------

    print("\nWrike write-token refresh successful.")
    print("-------------------------------------")
    print("New write access token saved.")
    print("Replacement write refresh token saved.")
    print("Read-only credentials were not changed.")
    print("Token values have not been displayed.")


# --------------------------------------------------
# 6. Run directly
# --------------------------------------------------

if __name__ == "__main__":

    try:
        refresh_write_token()

    except (ValueError, RuntimeError) as error:
        print(f"\nERROR: {error}")
