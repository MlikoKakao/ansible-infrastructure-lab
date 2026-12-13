import argparse
import sys
import requests


def check_server(url, timeout):
    try:
        response = requests.get(url, timeout=timeout)

        if 200 <= response.status_code < 300:
            print(f"[OK] {url} - HTTP {response.status_code}")
            return True

        print(f"[FAIL] {url} - HTTP {response.status_code}")
        return False

    except requests.exceptions.Timeout:
        print(f"[FAIL] {url} - Request timed out")
        return False

    except requests.exceptions.ConnectionError:
        print(f"[FAIL] {url} - Connection failed")
        return False

    except requests.exceptions.RequestException as e:
        print(f"[FAIL] {url} - {e}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Infrastructure health verification"
    )

    parser.add_argument("urls", nargs="+")
    parser.add_argument("--timeout", type=float, default=5)

    args = parser.parse_args()

    results = []

    for url in args.urls:
        results.append(check_server(url, args.timeout))

    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
