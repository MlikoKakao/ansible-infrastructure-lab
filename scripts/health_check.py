import requests

def check_http(url: str, expected_content: str = "") -> bool:
    try:
        response = requests.get(url, timeout=5)
        return (
            response.status_code == 200
            and expected_content in response.text
        )
    except requests.RequestException:
        return False
