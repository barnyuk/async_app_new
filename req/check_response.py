from infrastructure.server.client import HttpServerClient
from infrastructure.server.mapper import process_stations
from infrastructure.server.api_model import ServerResponse
import asyncio

client = HttpServerClient()

print(*asyncio.run(client.fetch_info('acd55838ec784193908a3dc9df5badd7', [('BE_CLOUD', '712242')])))

