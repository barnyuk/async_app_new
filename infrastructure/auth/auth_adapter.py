import aiohttp

from datetime import datetime, timezone

from application.models.access_token import AccessToken

from infrastructure.auth.api_model import TokenResponse


class AuthAdapter:

    TOKEN_URL = (
        "https://xn--80atti9b.xn--80ad2a0b1c.xn--90ais/"
        "elitegis/tokens/generateToken/"
    )

    TIMEOUT = 5

    timeout = aiohttp.ClientTimeout(total=TIMEOUT)

    async def authenticate(self, username: str, password: str) -> AccessToken:
        form_data = {
            "username": username,
            "password": password,
            "f": "json",
        }

        async with aiohttp.ClientSession(timeout=self.timeout) as session:
            async with session.post(self.TOKEN_URL, data=form_data) as resp:
                resp.raise_for_status()
                token_response = TokenResponse.model_validate(
                    await resp.json()
                )

        expires_at = datetime.fromtimestamp(
            token_response.expires / 1000,
            tz=timezone.utc
        )

        return AccessToken(
            value=token_response.token,
            expires_at=expires_at,
        )
