from application.models.access_token import AccessToken
from datetime import datetime, timedelta, timezone
from application.use_cases.authentication import RestoreSessionUseCase
import asyncio

class TokenManager:

    def __init__(self, restore_use_case: RestoreSessionUseCase) -> None:

        self._token: AccessToken | None = None

        self.restore_use_case = restore_use_case
        self._lock = asyncio.Lock()

    def set_token(self, token: AccessToken) -> None:

        self._token = token

    def is_token_valid(self) -> bool:

        if self._token is None:
            return False

        refresh_before = timedelta(minutes=2)

        refresh_at = self._token.expires_at - refresh_before

        return datetime.now(timezone.utc) < refresh_at

    async def get_valid_token(self) -> AccessToken | None:

        if self.is_token_valid():
            return self._token

        async with self._lock:
            if self.is_token_valid():
                return self._token

            access_token = await self.restore_use_case.execute()

            if access_token is None:
                return None

            self.set_token(access_token)

        return access_token

