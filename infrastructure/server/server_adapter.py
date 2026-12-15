from application.models.parsed_station import ParsedStation
from application.services.token_manager import TokenManager
from infrastructure.server.api_model import ServerResponse
from infrastructure.server.client import HttpServerClient
from infrastructure.server.mapper import process_stations


class ServerAdapter:
    def __init__(self, client: HttpServerClient, token_manager: TokenManager):
        self.client = client
        self.token_manager = token_manager

    async def fetch_info(self, bsn_data: list[tuple[str, str]]) -> list[ParsedStation]:

        access_token = await self.token_manager.get_valid_token()

        if access_token is None:
            raise RuntimeError(
                "Необходима авторизация для получения данных с сервера"
            )

        responses = await self.client.fetch_info(
            token=access_token.value,
            items=bsn_data
        )

        if len(responses) != len(bsn_data):
            raise RuntimeError(
                "Количество ответов сервера не соответствует количеству отправленных запросов"
            )

        stations = []

        for item, response in zip(bsn_data, responses):
            if response is None:
                raise RuntimeError(f"Не удалось получить данные для БС: {item}")

            server_response = ServerResponse.model_validate(
                response
            )

            parsed_stations = process_stations(
                response=server_response,
                bsn_data=item
            )

            if not parsed_stations:
                raise RuntimeError(
                    f"Сервер не вернул данные для БС: {item}"
                )

            stations.extend(parsed_stations)

        return stations
