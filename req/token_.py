import requests

username = ""
password = ""
TOKEN_URL = "https://xn--80atti9b.xn--80ad2a0b1c.xn--90ais/elitegis/tokens/generateToken/"

REQUEST_TIMEOUT = 5


def get_token() -> str:
    """Read credentials from the environment and request a token."""

    if not username or not password:
        raise ValueError("Set login and password in the environment or .env file.")

    response = requests.post(
        TOKEN_URL,
        data={"username": username, "password": password, "f": "json"},
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()
    payload = response.json()
    print(payload)
    token = payload.get("token") if isinstance(payload, dict) else None
    if not isinstance(token, str) or not token:
        raise ValueError("Authentication failed: the service did not return a token.")
    return token


get_token()
