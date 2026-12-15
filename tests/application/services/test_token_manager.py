import asyncio

from datetime import datetime, timedelta, timezone

from application.models.access_token import AccessToken
from application.services.token_manager import TokenManager


class FakeRestoreSessionUseCase:

    def __init__(self, access_token=None):
        self.access_token = access_token
        self.call_count = 0

    async def execute(self):
        self.call_count += 1
        return self.access_token

class SlowFakeRestoreSessionUseCase:

    def __init__(self, access_token):
        self.access_token = access_token
        self.call_count = 0

    async def execute(self):
        self.call_count += 1

        await asyncio.sleep(0.05)

        return self.access_token

def test_valid_token_is_returned_without_refresh():

    existing_token = AccessToken(
        value="existing-token",
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=30)
    )

    restore_use_case = FakeRestoreSessionUseCase()

    token_manager = TokenManager(restore_use_case)

    token_manager.set_token(existing_token)

    result = asyncio.run(token_manager.get_valid_token())

    assert result == existing_token
    assert restore_use_case.call_count == 0

def test_missing_token_triggers_restore():

    new_token = AccessToken(
        value="new-token",
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=30)
    )

    restore_use_case = FakeRestoreSessionUseCase(new_token)

    token_manager = TokenManager(restore_use_case)

    result = asyncio.run(token_manager.get_valid_token())

    assert result == new_token
    assert restore_use_case.call_count == 1

    # Повторный запрос не должен запускать восстановление
    second_result = asyncio.run(token_manager.get_valid_token())

    assert second_result == new_token
    assert restore_use_case.call_count == 1

def test_expiring_token_triggers_refresh():

    old_token = AccessToken(
        value="old-token",
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=1)
    )

    new_token = AccessToken(
        value="refreshed-token",
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=30)
    )

    restore_use_case = FakeRestoreSessionUseCase(new_token)

    token_manager = TokenManager(restore_use_case)

    token_manager.set_token(old_token)

    result = asyncio.run(token_manager.get_valid_token())

    assert result == new_token
    assert result != old_token
    assert restore_use_case.call_count == 1

def test_restore_returns_none_when_restore_fails():

    restore_use_case = FakeRestoreSessionUseCase(None)

    token_manager = TokenManager(restore_use_case)

    result = asyncio.run(token_manager.get_valid_token())

    assert result is None
    assert restore_use_case.call_count == 1

def test_concurrent_requests_refresh_only_once():

    new_token = AccessToken(
        value="concurrent-token",
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=30)
    )

    restore_use_case = SlowFakeRestoreSessionUseCase(new_token)

    token_manager = TokenManager(restore_use_case)

    async def request_tokens():
        return await asyncio.gather(
            *[
                token_manager.get_valid_token()
                for _ in range(5)
            ]
        )

    results = asyncio.run(request_tokens())

    assert results == [new_token] * 5
    assert restore_use_case.call_count == 1

