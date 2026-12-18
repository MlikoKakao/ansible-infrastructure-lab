from unittest.mock import patch

import requests

from scripts.health_check import check_http


URL = "http://192.168.122.247"


@patch("scripts.health_check.requests.get")
def test_healthy(mock_get):
    mock_get.return_value.status_code = 200
    mock_get.return_value.text = "web-01"

    assert check_http(URL, "web-01") is True


@patch("scripts.health_check.requests.get")
def test_unavailable(mock_get):
    mock_get.return_value.status_code = 503

    assert check_http(URL) is False


@patch("scripts.health_check.requests.get")
def test_connection_refused(mock_get):
    mock_get.side_effect = requests.ConnectionError

    assert check_http(URL) is False


@patch("scripts.health_check.requests.get")
def test_timeout(mock_get):
    mock_get.side_effect = requests.Timeout

    assert check_http(URL) is False


@patch("scripts.health_check.requests.get")
def test_unexpected_content(mock_get):
    mock_get.return_value.status_code = 200
    mock_get.return_value.text = "Unexpected content"

    assert check_http(URL, "web-01") is False
