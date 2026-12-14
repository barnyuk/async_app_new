import asyncio

from datetime import datetime, timezone

from application.models.access_token import AccessToken
from application.use_cases.authentication import (
    AuthenticateUserUseCase, RestoreSessionUseCase
)


class FakeAuthPort:

    def __init__(self, access_token):
        self.access_token = access_token
        self.received_credentials = None

    async def authenticate(self, username, password):
        self.received_credentials = (username, password)
        return self.access_token


class FakeFailingAuthPort:

    async def authenticate(self, username, password):
        raise RuntimeError("Ошибка авторизации")


class FakeCredentialsPort:

    def __init__(self):
        self.saved_credentials = None

    def save_credentials(self, username, password):
        self.saved_credentials = (username, password)


def test_successful_authentication():

    # Подготавливаем тестовые данные
    expected_token = AccessToken(
        value="fake-token",
        expires_at=datetime(2030, 1, 1, tzinfo=timezone.utc)
    )

    auth_port = FakeAuthPort(expected_token)
    credentials_port = FakeCredentialsPort()

    use_case = AuthenticateUserUseCase(
        auth_port=auth_port,
        credentials_port=credentials_port
    )

    # Выполняем сценарий
    result = asyncio.run(
        use_case.execute(
            username="test_user",
            password="test_password"
        )
    )

    # Проверяем результат
    assert result == expected_token

    # Проверяем передачу учётных данных на авторизацию
    assert auth_port.received_credentials == (
        "test_user",
        "test_password"
    )

    # Проверяем сохранение учётных данных
    assert credentials_port.saved_credentials == (
        "test_user",
        "test_password"
    )

import pytest


def test_credentials_not_saved_when_authentication_fails():

    auth_port = FakeFailingAuthPort()
    credentials_port = FakeCredentialsPort()

    use_case = AuthenticateUserUseCase(
        auth_port=auth_port,
        credentials_port=credentials_port
    )

    with pytest.raises(RuntimeError, match="Ошибка авторизации"):
        asyncio.run(
            use_case.execute(
                username="test_user",
                password="wrong_password"
            )
        )

    assert credentials_port.saved_credentials is None


class FakeRestoreCredentialsPort:

    def __init__(self, credentials=None):
        self.credentials = credentials

    def get_credentials(self):
        return self.credentials

class FakeRestoreAuthPort:

    def __init__(self, access_token):
        self.access_token = access_token
        self.called = False
        self.received_credentials = None

    async def authenticate(self, username, password):
        self.called = True
        self.received_credentials = (username, password)
        return self.access_token

def test_restore_session_successfully():

    expected_token = AccessToken(
        value="restored-token",
        expires_at=datetime(2030, 1, 1, tzinfo=timezone.utc)
    )

    auth_port = FakeRestoreAuthPort(expected_token)

    credentials_port = FakeRestoreCredentialsPort(
        credentials=("test_user", "test_password")
    )

    use_case = RestoreSessionUseCase(
        auth_port=auth_port,
        credentials_port=credentials_port
    )

    result = asyncio.run(use_case.execute())

    assert result == expected_token

    assert auth_port.called is True

    assert auth_port.received_credentials == (
        "test_user",
        "test_password"
    )

def test_restore_session_without_credentials():

    expected_token = AccessToken(
        value="fake-token",
        expires_at=datetime(2030, 1, 1, tzinfo=timezone.utc)
    )

    auth_port = FakeRestoreAuthPort(expected_token)

    credentials_port = FakeRestoreCredentialsPort(
        credentials=None
    )

    use_case = RestoreSessionUseCase(
        auth_port=auth_port,
        credentials_port=credentials_port
    )

    result = asyncio.run(use_case.execute())

    assert result is None

    assert auth_port.called is False