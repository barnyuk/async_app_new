from typing import Protocol

from application.models.access_token import AccessToken


class AuthPort(Protocol):

    async def authenticate(
        self,
        username: str,
        password: str
    ) -> AccessToken:
        ...