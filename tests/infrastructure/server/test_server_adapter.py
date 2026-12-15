import asyncio

from datetime import datetime, timedelta, timezone

from application.models.access_token import AccessToken
from infrastructure.server.server_adapter import ServerAdapter


class FakeTokenManager:

    def __init__(self, access_token=None):
        self.access_token = access_token
        self.call_count = 0

    async def get_valid_token(self):
        self.call_count += 1
        return self.access_token


class FakeHttpServerClient:

    def __init__(self, responses):
        self.responses = responses
        self.call_count = 0
        self.received_token = None
        self.received_items = None

    async def fetch_info(self, token, items):
        self.call_count += 1

        self.received_token = token
        self.received_items = items

        return self.responses


def make_server_response(
    bsn: int = 123,
    city: str = "Минск",
    street: str = "Ленина"
):
    return {
        "features": [
            {
                "attributes": {
                    "oblast": "Минская",
                    "district": "Минский",
                    "city": city,
                    "street": street,
                    "bsn": bsn,
                    "standart": "LTE",
                    "freq": "1800",
                    "azimuth": 90.0,
                    "status": "Эксплуатация",
                }
            }
        ]
    }

def make_access_token():

    return AccessToken(
        value="test-token",
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=30)
    )

def test_fetch_info_returns_parsed_stations():

    # Подготавливаем данные
    bsn_data = [("A1", "123")]

    access_token = make_access_token()

    token_manager = FakeTokenManager(access_token)

    client = FakeHttpServerClient(
        responses=[make_server_response()]
    )

    # Создаём адаптер
    adapter = ServerAdapter(
        client=client,
        token_manager=token_manager
    )

    # Выполняем сценарий
    result = asyncio.run(
        adapter.fetch_info(bsn_data)
    )

    # Проверяем получение токена
    assert token_manager.call_count == 1

    # Проверяем HTTP-запрос
    assert client.call_count == 1
    assert client.received_token == "test-token"
    assert client.received_items == bsn_data

    # Проверяем результат обработки
    assert len(result) == 1

    station = result[0]

    assert station.operator == "A1"
    assert station.bsn_id == "123"
    assert station.address == (
        "Минская обл., Минский р-н., н.п. Минск, Ленина"
    )

    assert station.standart_in_use == ["LTE"]
    assert station.freq_in_use == {"1800": [90.0]}

    assert station.standart_builders == []
    assert station.freq_builders == {}
import pytest


def test_fetch_info_raises_when_token_missing():

    bsn_data = [("A1", "123")]

    token_manager = FakeTokenManager(
        access_token=None
    )

    client = FakeHttpServerClient(
        responses=[make_server_response()]
    )

    adapter = ServerAdapter(
        client=client,
        token_manager=token_manager
    )

    with pytest.raises(
        RuntimeError,
        match="Необходима авторизация"
    ):
        asyncio.run(
            adapter.fetch_info(bsn_data)
        )

    # Проверяем обращение к TokenManager
    assert token_manager.call_count == 1

    # HTTP-запрос не должен выполняться
    assert client.call_count == 0


def test_fetch_info_raises_when_station_request_fails():

    bsn_data = [("A1", "123")]

    token_manager = FakeTokenManager(
        make_access_token()
    )

    client = FakeHttpServerClient(
        responses=[None]
    )

    adapter = ServerAdapter(
        client=client,
        token_manager=token_manager
    )

    with pytest.raises(
        RuntimeError,
        match="Не удалось получить данные для БС"
    ):
        asyncio.run(
            adapter.fetch_info(bsn_data)
        )

    assert token_manager.call_count == 1
    assert client.call_count == 1


def test_fetch_info_returns_multiple_stations():

    bsn_data = [
        ("A1", "123"),
        ("BEST", "456"),
    ]

    token_manager = FakeTokenManager(
        make_access_token()
    )

    client = FakeHttpServerClient(
        responses=[
            make_server_response(
                bsn=123,
                city="Минск",
                street="Ленина"
            ),
            make_server_response(
                bsn=456,
                city="Брест",
                street="Советская"
            ),
        ]
    )

    adapter = ServerAdapter(
        client=client,
        token_manager=token_manager
    )

    result = asyncio.run(
        adapter.fetch_info(bsn_data)
    )

    # Проверяем количество станций
    assert len(result) == 2

    # Проверяем соответствие исходным запросам
    assert result[0].operator == "A1"
    assert result[0].bsn_id == "123"

    assert result[1].operator == "BEST"
    assert result[1].bsn_id == "456"

    # Проверяем адреса
    assert "Минск" in result[0].address
    assert "Брест" in result[1].address

    # Проверяем количество обращений
    assert token_manager.call_count == 1
    assert client.call_count == 1

    assert client.received_items == bsn_data


def test_fetch_info_raises_when_station_data_missing():

    bsn_data = [
        ("A1", "123"),
        ("BEST", "456"),
    ]

    token_manager = FakeTokenManager(
        make_access_token()
    )

    client = FakeHttpServerClient(
        responses=[
            make_server_response(),
            {"features": []},
        ]
    )

    adapter = ServerAdapter(
        client=client,
        token_manager=token_manager
    )

    with pytest.raises(
        RuntimeError,
        match="Сервер не вернул данные для БС"
    ):
        asyncio.run(
            adapter.fetch_info(bsn_data)
        )

    assert token_manager.call_count == 1
    assert client.call_count == 1