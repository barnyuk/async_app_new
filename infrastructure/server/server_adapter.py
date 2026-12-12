from application.models.parsed_station import ParsedStation

from infrastructure.server.api_model import ServerResponse
from infrastructure.server.client import HttpServerClient
from infrastructure.server.mapper import process_stations


class ServerAdapter:
    def __init__(self, client: HttpServerClient):
        self.client = client

    async def fetch_info(self, bsn_data: list[tuple[str, str]]) -> list[ParsedStation]:

        # Получаем ответы на все запросы
        responses = await self.client.fetch_info(bsn_data)

        if len(responses) != len(bsn_data):
            raise RuntimeError(
                "Количество ответов сервера не соответствует количеству отправленных запросов"
            )

        stations = []

        # Обрабатываем каждый ответ
        for item, response in zip(bsn_data, responses):
            if response is None:
                raise RuntimeError(f"Не удалось получить данные для БС: {item}")

            # Валидируем структуру ответа сервера
            server_response = ServerResponse.model_validate(response)

            # Преобразуем ответ в ParsedStation
            parsed_stations = process_stations(response=server_response, bsn_data=item)

            stations.extend(parsed_stations)

        return stations
