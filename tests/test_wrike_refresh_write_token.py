
from dotenv import dotenv_values
import requests

from scripts import wrike_refresh_write_token as refresh_module


class MockResponse:

    def __init__(self, data=None, status_code=200):
        self.data = data or {}
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(
                f"HTTP {self.status_code}"
            )

    def json(self):
        return self.data


def prepare_env(tmp_path):

    env_file = tmp_path / ".env"

    env_file.write_text(
        "\n".join([
            "WRIKE_CLIENT_ID=test-client",
            "WRIKE_CLIENT_SECRET=test-secret",
            "WRIKE_WRITE_REFRESH_TOKEN=old-write-refresh",
            "WRIKE_WRITE_ACCESS_TOKEN=old-write-access",
            "WRIKE_REFRESH_TOKEN=original-read-refresh",
            "WRIKE_ACCESS_TOKEN=original-read-access",
            "WRIKE_API_HOST=app-eu.wrike.com",
        ]),
        encoding="utf-8",
    )

    refresh_module.ENV_FILE = env_file

    return env_file


def test_successful_refresh_saves_new_write_tokens(
    tmp_path, monkeypatch
):

    env_file = prepare_env(tmp_path)

    def mock_post(*args, **kwargs):

        assert args[0] == refresh_module.TOKEN_URL
        assert kwargs["data"]["grant_type"] == "refresh_token"
        assert kwargs["data"]["scope"] == "Default, wsReadWrite"

        return MockResponse({
            "access_token": "new-write-access",
            "refresh_token": "new-write-refresh",
        })

    monkeypatch.setattr(
        refresh_module.requests,
        "post",
        mock_post,
    )

    refresh_module.refresh_write_token()

    config = dotenv_values(env_file)

    assert config["WRIKE_WRITE_ACCESS_TOKEN"] == "new-write-access"
    assert config["WRIKE_WRITE_REFRESH_TOKEN"] == "new-write-refresh"


def test_failed_refresh_does_not_change_credentials(
    tmp_path, monkeypatch
):

    env_file = prepare_env(tmp_path)

    def mock_post(*args, **kwargs):
        return MockResponse(status_code=401)

    monkeypatch.setattr(
        refresh_module.requests,
        "post",
        mock_post,
    )

    try:
        refresh_module.refresh_write_token()
        assert False, "Expected refresh to fail"
    except RuntimeError:
        pass

    config = dotenv_values(env_file)

    assert config["WRIKE_WRITE_ACCESS_TOKEN"] == "old-write-access"
    assert config["WRIKE_WRITE_REFRESH_TOKEN"] == "old-write-refresh"


def test_read_only_credentials_remain_unchanged(
    tmp_path, monkeypatch
):

    env_file = prepare_env(tmp_path)

    def mock_post(*args, **kwargs):
        return MockResponse({
            "access_token": "new-write-access",
            "refresh_token": "new-write-refresh",
        })

    monkeypatch.setattr(
        refresh_module.requests,
        "post",
        mock_post,
    )

    refresh_module.refresh_write_token()

    config = dotenv_values(env_file)

    assert config["WRIKE_ACCESS_TOKEN"] == "original-read-access"
    assert config["WRIKE_REFRESH_TOKEN"] == "original-read-refresh"


def test_incomplete_response_does_not_change_credentials(
    tmp_path, monkeypatch
):

    env_file = prepare_env(tmp_path)

    def mock_post(*args, **kwargs):
        return MockResponse({
            "access_token": "new-write-access",
        })

    monkeypatch.setattr(
        refresh_module.requests,
        "post",
        mock_post,
    )

    try:
        refresh_module.refresh_write_token()
        assert False, "Expected incomplete response to fail"
    except RuntimeError:
        pass

    config = dotenv_values(env_file)

    assert config["WRIKE_WRITE_ACCESS_TOKEN"] == "old-write-access"
    assert config["WRIKE_WRITE_REFRESH_TOKEN"] == "old-write-refresh"

def test_failed_atomic_replace_preserves_original_env(
    tmp_path, monkeypatch
):

    env_file = prepare_env(tmp_path)
    original_content = env_file.read_text(encoding="utf-8")

    def mock_post(*args, **kwargs):
        return MockResponse({
            "access_token": "new-write-access",
            "refresh_token": "new-write-refresh",
        })

    def mock_replace(*args, **kwargs):
        raise OSError("Simulated file replacement failure")

    monkeypatch.setattr(
        refresh_module.requests,
        "post",
        mock_post,
    )

    monkeypatch.setattr(
        refresh_module.os,
        "replace",
        mock_replace,
    )

    try:
        refresh_module.refresh_write_token()
        assert False, "Expected file replacement to fail"
    except RuntimeError:
        pass

    assert env_file.read_text(encoding="utf-8") == original_content
