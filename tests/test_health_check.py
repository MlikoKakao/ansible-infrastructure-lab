from unittest.mock import patch

import requests

from scripts.health_check import check_http

URL = "http://192.168.122.247"

@patch("scripts.health_check.requests.get")
def test_healthy(mock_get):
    mock_get.return_value.status_code = 200
    mock_get.return_value.text = "web-01"
