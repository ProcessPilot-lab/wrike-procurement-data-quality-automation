
import json
import pytest

from scripts import wrike_write_client as client


# --------------------------------------------------
# 1. Shared test configuration
# --------------------------------------------------

def configure_client(monkeypatch, token="MOCK_TOKEN"):
    monkeypatch.setattr(
        client, "get_access_token", lambda: token
    )
    monkeypatch.setattr(
        client, "API_HOST", "app-eu.wrike.com"
    )


# --------------------------------------------------
# 2. Mock API response
# --------------------------------------------------

class MockResponse:

    def __init__(self, status_code=200, data=None):
        self.status_code = status_code
        self._data = data or {
            "data": [
                {"id": "MOCK_TASK_001", "title": "Mock task"}
            ]
        }

    def raise_for_status(self):
        if self.status_code >= 400:
            raise client.requests.HTTPError(
                f"HTTP {self.status_code}"
            )

    def json(self):
        return self._data


# --------------------------------------------------
# 3. Dry-run safety tests
# --------------------------------------------------

def test_create_dry_run_does_not_call_api(monkeypatch):

    def unexpected_call(*args, **kwargs):
        pytest.fail("API should not be called during dry run")

    monkeypatch.setattr(client.requests, "post", unexpected_call)

    result = client.create_exception_task(
        folder_id="TEST_FOLDER",
        title="TEST-EXC-001",
        description="Test exception",
        custom_fields=[{"id": "TEST_FIELD", "value": "TEST"}],
    )

    assert result["dry_run"] is True
    assert result["operation"] == "create"


def test_update_dry_run_does_not_call_api(monkeypatch):

    def unexpected_call(*args, **kwargs):
        pytest.fail("API should not be called during dry run")

    monkeypatch.setattr(client.requests, "put", unexpected_call)

    result = client.update_exception_task(
        task_id="TEST_TASK",
        custom_fields=[{"id": "TEST_FIELD", "value": "Updated"}],
    )

    assert result["dry_run"] is True
    assert result["operation"] == "update"


# --------------------------------------------------
# 4. Protected-field tests
# --------------------------------------------------

def test_update_blocks_resolution_verified():

    with pytest.raises(ValueError, match="protected"):
        client.update_exception_task(
            task_id="TEST_TASK",
            custom_fields=[
                {"id": "IEAG44OAJUAN4JCM", "value": "Yes"}
            ],
        )


def test_update_blocks_resolution_notes():

    with pytest.raises(ValueError, match="protected"):
        client.update_exception_task(
            task_id="TEST_TASK",
            custom_fields=[
                {"id": "IEAG44OAJUAN4JCP", "value": "Resolved"}
            ],
        )


def test_update_blocks_mixed_protected_and_unprotected_fields():

    custom_fields = [
        {"id": "ORDINARY-TEST-FIELD", "value": "Test value"},
        {"id": "IEAG44OAJUAN4JCM", "value": "Yes"},
    ]

    with pytest.raises(ValueError, match="Resolution fields are protected"):
        client.update_exception_task(
            task_id="DRY-RUN-TEST",
            custom_fields=custom_fields,
            dry_run=True,
        )


# --------------------------------------------------
# 5. Input-validation tests
# --------------------------------------------------

def test_rejects_custom_fields_that_are_not_a_list():

    with pytest.raises(ValueError):
        client.create_exception_task(
            folder_id="TEST_FOLDER",
            title="TEST",
            description="Test",
            custom_fields="invalid",
        )


def test_rejects_custom_field_without_id():

    with pytest.raises(ValueError):
        client.create_exception_task(
            folder_id="TEST_FOLDER",
            title="TEST",
            description="Test",
            custom_fields=[{"value": "TEST"}],
        )


def test_rejects_custom_field_without_value():

    with pytest.raises(ValueError):
        client.create_exception_task(
            folder_id="TEST_FOLDER",
            title="TEST",
            description="Test",
            custom_fields=[{"id": "TEST_FIELD"}],
        )


def test_create_rejects_invalid_importance():

    with pytest.raises(ValueError):
        client.create_exception_task(
            folder_id="TEST_FOLDER",
            title="TEST",
            description="Test",
            custom_fields=[{"id": "TEST_FIELD", "value": "TEST"}],
            importance="Urgent",
        )


# --------------------------------------------------
# 6. Mocked create API test
# --------------------------------------------------

def test_create_sends_correct_api_request(monkeypatch):

    configure_client(monkeypatch)

    captured = {}

    def mock_post(url, **kwargs):
        captured["url"] = url
        captured.update(kwargs)
        return MockResponse()

    monkeypatch.setattr(client.requests, "post", mock_post)

    custom_fields = [
        {"id": "TEST_FIELD", "value": "TEST"}
    ]

    result = client.create_exception_task(
        folder_id="TEST_FOLDER",
        title="TEST-EXC-001",
        description="Test exception",
        custom_fields=custom_fields,
        dry_run=False,
    )

    assert captured["url"] == (
        "https://app-eu.wrike.com/api/v4/"
        "folders/TEST_FOLDER/tasks"
    )
    assert captured["headers"]["Authorization"] == "Bearer MOCK_TOKEN"
    assert captured["timeout"] == 30
    assert captured["params"]["title"] == "TEST-EXC-001"
    assert json.loads(captured["params"]["customFields"]) == custom_fields
    assert result["dry_run"] is False
    assert result["task"]["id"] == "MOCK_TASK_001"


# --------------------------------------------------
# 7. Mocked update API test
# --------------------------------------------------

def test_update_sends_correct_api_request(monkeypatch):

    configure_client(monkeypatch)

    captured = {}

    def mock_put(url, **kwargs):
        captured["url"] = url
        captured.update(kwargs)
        return MockResponse()

    monkeypatch.setattr(client.requests, "put", mock_put)

    custom_fields = [
        {"id": "ORDINARY-TEST-FIELD", "value": "Updated"}
    ]

    result = client.update_exception_task(
        task_id="MOCK_TASK_001",
        custom_fields=custom_fields,
        dry_run=False,
    )

    assert captured["url"] == (
        "https://app-eu.wrike.com/api/v4/"
        "tasks/MOCK_TASK_001"
    )
    assert captured["headers"]["Authorization"] == "Bearer MOCK_TOKEN"
    assert captured["timeout"] == 30
    assert json.loads(captured["params"]["customFields"]) == custom_fields
    assert result["dry_run"] is False
    assert result["task"]["id"] == "MOCK_TASK_001"


# --------------------------------------------------
# 8. HTTP error-handling tests
# --------------------------------------------------

def test_create_handles_http_error(monkeypatch):

    configure_client(monkeypatch)

    def mock_post(url, **kwargs):
        return MockResponse(status_code=400)

    monkeypatch.setattr(client.requests, "post", mock_post)

    with pytest.raises(RuntimeError, match="creation failed"):
        client.create_exception_task(
            folder_id="TEST_FOLDER",
            title="TEST",
            description="Test",
            custom_fields=[{"id": "TEST_FIELD", "value": "TEST"}],
            dry_run=False,
        )


def test_update_handles_http_error(monkeypatch):

    configure_client(monkeypatch)

    def mock_put(url, **kwargs):
        return MockResponse(status_code=400)

    monkeypatch.setattr(client.requests, "put", mock_put)

    with pytest.raises(RuntimeError, match="update failed"):
        client.update_exception_task(
            task_id="TEST_TASK",
            custom_fields=[{"id": "TEST_FIELD", "value": "Updated"}],
            dry_run=False,
        )


# --------------------------------------------------
# 9. Token-refresh tests
# --------------------------------------------------

def test_create_refreshes_token_and_retries_once(monkeypatch):

    configure_client(monkeypatch)

    tokens = iter(["OLD_TOKEN", "NEW_TOKEN"])
    monkeypatch.setattr(
        client, "get_access_token", lambda: next(tokens)
    )

    refresh_calls = []
    monkeypatch.setattr(
        client, "refresh_write_token",
        lambda: refresh_calls.append("refreshed")
    )

    request_calls = []

    def mock_post(url, **kwargs):
        request_calls.append(kwargs["headers"]["Authorization"])

        if len(request_calls) == 1:
            return MockResponse(status_code=401)

        return MockResponse()

    monkeypatch.setattr(client.requests, "post", mock_post)

    result = client.create_exception_task(
        folder_id="TEST_FOLDER",
        title="TEST-EXC-001",
        description="Test exception",
        custom_fields=[{"id": "TEST_FIELD", "value": "TEST"}],
        dry_run=False,
    )

    assert request_calls == [
        "Bearer OLD_TOKEN",
        "Bearer NEW_TOKEN",
    ]
    assert refresh_calls == ["refreshed"]
    assert result["task"]["id"] == "MOCK_TASK_001"


def test_update_refreshes_token_and_retries_once(monkeypatch):

    configure_client(monkeypatch)

    tokens = iter(["OLD_TOKEN", "NEW_TOKEN"])
    monkeypatch.setattr(
        client, "get_access_token", lambda: next(tokens)
    )

    refresh_calls = []
    monkeypatch.setattr(
        client, "refresh_write_token",
        lambda: refresh_calls.append("refreshed")
    )

    request_calls = []

    def mock_put(url, **kwargs):
        request_calls.append(kwargs["headers"]["Authorization"])

        if len(request_calls) == 1:
            return MockResponse(status_code=401)

        return MockResponse()

    monkeypatch.setattr(client.requests, "put", mock_put)

    result = client.update_exception_task(
        task_id="MOCK_TASK_001",
        custom_fields=[{"id": "TEST_FIELD", "value": "Updated"}],
        dry_run=False,
    )

    assert request_calls == [
        "Bearer OLD_TOKEN",
        "Bearer NEW_TOKEN",
    ]
    assert refresh_calls == ["refreshed"]
    assert result["task"]["id"] == "MOCK_TASK_001"


def test_failed_refresh_does_not_retry_request(monkeypatch):

    configure_client(monkeypatch)

    request_calls = []

    def mock_post(url, **kwargs):
        request_calls.append("called")
        return MockResponse(status_code=401)

    monkeypatch.setattr(client.requests, "post", mock_post)

    def failed_refresh():
        raise RuntimeError("Refresh failed")

    monkeypatch.setattr(
        client, "refresh_write_token", failed_refresh
    )

    with pytest.raises(
        RuntimeError,
        match="write-token refresh failed"
    ):
        client.create_exception_task(
            folder_id="TEST_FOLDER",
            title="TEST",
            description="Test",
            custom_fields=[
                {"id": "TEST_FIELD", "value": "TEST"}
            ],
            dry_run=False,
        )

    assert len(request_calls) == 1


def test_second_401_is_not_retried_again(monkeypatch):

    configure_client(monkeypatch)

    tokens = iter(["OLD_TOKEN", "NEW_TOKEN"])
    monkeypatch.setattr(
        client, "get_access_token", lambda: next(tokens)
    )

    refresh_calls = []
    monkeypatch.setattr(
        client, "refresh_write_token",
        lambda: refresh_calls.append("refreshed")
    )

    request_calls = []

    def mock_post(url, **kwargs):
        request_calls.append("called")
        return MockResponse(status_code=401)

    monkeypatch.setattr(client.requests, "post", mock_post)

    with pytest.raises(RuntimeError, match="creation failed"):
        client.create_exception_task(
            folder_id="TEST_FOLDER",
            title="TEST",
            description="Test",
            custom_fields=[{"id": "TEST_FIELD", "value": "TEST"}],
            dry_run=False,
        )

    assert len(request_calls) == 2
    assert len(refresh_calls) == 1


def test_http_500_does_not_trigger_refresh(monkeypatch):

    configure_client(monkeypatch)

    refresh_calls = []
    monkeypatch.setattr(
        client, "refresh_write_token",
        lambda: refresh_calls.append("refreshed")
    )

    def mock_post(url, **kwargs):
        return MockResponse(status_code=500)

    monkeypatch.setattr(client.requests, "post", mock_post)

    with pytest.raises(RuntimeError, match="creation failed"):
        client.create_exception_task(
            folder_id="TEST_FOLDER",
            title="TEST",
            description="Test",
            custom_fields=[{"id": "TEST_FIELD", "value": "TEST"}],
            dry_run=False,
        )

    assert refresh_calls == []
