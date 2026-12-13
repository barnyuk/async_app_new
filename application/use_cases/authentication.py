from application.use_cases.base_auth_use_case import BaseAuthUseCase
from application.models.access_token import AccessToken


class AuthenticateUserUseCase(BaseAuthUseCase):

    async def execute(
        self,
        username: str,
        password: str
    ) -> AccessToken:

        access_token = await self.auth_port.authenticate(
            username,
            password
        )

        self.credentials_port.save_credentials(
            username,
            password
        )

        return access_token

class RestoreSessionUseCase(BaseAuthUseCase):

    async def execute(self) -> AccessToken | None:
        credentials = self.credentials_port.get_credentials()

        if not credentials:
            return None

        username, password = credentials

        access_token = await self.auth_port.authenticate(
            username,
            password
        )

        return access_token