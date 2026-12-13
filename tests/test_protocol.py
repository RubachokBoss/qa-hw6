from unittest.mock import patch

import pytest
import requests

from ru.hse.OperationResponse import OperationResponse as R
from ru.hse.client.ApiClient import ApiClient


@pytest.mark.parametrize("body", [42, -3.25, 0.0, "a|b"])
def test_response_round_trip(body):
    encoded = R(R.SUCCEED, body).to_result_string()
    result = R.from_string(encoded)
    assert result.code == R.SUCCEED
    assert result.body == body
    assert type(result.body) is type(body)


def test_nested_response():
    result = R.from_string("4|3|5|1|bad data")
    assert result.code == R.INCORRECT_RESPONSE
    assert result.body.code == R.UNDEFINED_ERROR
    assert result.body.body == "bad data"
    assert "bad data" in str(result)


@pytest.mark.parametrize("raw", ["", "-1", "0|2|!", "0|2|YQ==", "0|4|abc"])
def test_invalid_response(raw):
    assert R.from_string(raw).code == R.UNDEFINED_ERROR


def test_withdraw_request():
    api = ApiClient("https://example.org")
    with patch("requests.post") as post:
        post.return_value.text = "0"
        assert api.withdraw("user", 42, 3.5).code == R.SUCCEED
        post.assert_called_once_with(
            "https://example.org/account/withdraw",
            json={"login": "user", "session": 42, "amount": 3.5},
            timeout=10,
        )


def test_timeout():
    with patch("requests.post", side_effect=requests.Timeout):
        response = ApiClient("https://example.org").get_balance("user", 1)
    assert response.code == R.CONNECTION_ERROR


def test_ping_retries():
    api = ApiClient("http://localhost:7000")
    with patch(
        "ru.hse.client.ApiClient.create_connection", side_effect=OSError
    ) as connect:
        assert not api.ping("localhost", 2)
        assert connect.call_count == 3
