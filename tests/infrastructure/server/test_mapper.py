from application.models.parsed_station import ParsedStation
from infrastructure.server.api_model import ServerResponse
from infrastructure.server.mapper import process_stations
from tests.infrastructure.server.response_example import data


def test_mapper_process_stations():
    resp = ServerResponse.model_validate(data)

    parsed = process_stations(resp, ('BE_CLOUD', '712242'))

    assert isinstance(parsed[0], ParsedStation) , 'mapper вернул не ParsedStation'


