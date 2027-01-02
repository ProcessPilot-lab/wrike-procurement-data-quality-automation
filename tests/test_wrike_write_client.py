
import json
import pytest

from scripts import wrike_write_client as client


# --------------------------------------------------
# 1. Existing dry-run safety tests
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
# 2. Existing protected-field tests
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
# 3. Existing input-validation tests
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
# 4. Mocked API response helper
# --------------------------------------------------

class MockResponse:

    def __init__(self, status_code=200, data=None):
        self.status_code = status_code
        self._data = data or {
            "data": [{"id": "MOCK_TASK_001", "title": "Mock task"}]
        }

    def raise_for_status(self):
        if self.status_code >= 400:
            raise client.requests.HTTPError(
                f"HTTP {self.status_code}"
            )

    def json(self):
        return self._data


# --------------------------------------------------
# 5. Mocked create API tests
# --------------------------------------------------

def test_create_sends_correct_api_request(monkeypatch):

    monkeypatch.setattr(client, "ACCESS_TOKEN", "MOCK_TOKEN")
    monkeypatch.setattr(client, "API_HOST", "app-eu.wrike.com")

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
# 6. Mocked update API tests
# --------------------------------------------------

def test_update_sends_correct_api_request(monkeypatch):

    monkeypatch.setattr(client, "ACCESS_TOKEN", "MOCK_TOKEN")
    monkeypatch.setattr(client, "API_HOST", "app-eu.wrike.com")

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
# 7. API error-handling tests
# --------------------------------------------------

def test_create_handles_http_error(monkeypatch):

    monkeypatch.setattr(client, "ACCESS_TOKEN", "MOCK_TOKEN")
    monkeypatch.setattr(client, "API_HOST", "app-eu.wrike.com")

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

    monkeypatch.setattr(client, "ACCESS_TOKEN", "MOCK_TOKEN")
    monkeypatch.setattr(client, "API_HOST", "app-eu.wrike.com")

    def mock_put(url, **kwargs):
        return MockResponse(status_code=400)

    monkeypatch.setattr(client.requests, "put", mock_put)

    with pytest.raises(RuntimeError, match="update failed"):
        client.update_exception_task(
            task_id="TEST_TASK",
            custom_fields=[{"id": "TEST_FIELD", "value": "Updated"}],
            dry_run=False,
        )
