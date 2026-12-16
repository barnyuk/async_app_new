from infrastructure.server.client import HttpServerClient
from infrastructure.server.mapper import process_stations
from infrastructure.server.api_model import ServerResponse
import asyncio
import json

client = HttpServerClient()

user = asyncio.run(client.fetch_info('374cd9ed6051469db8dd75fdef52c0ce', [('BE_CLOUD', '712242')]))[0]

json_output = json.dumps(user, indent=4, ensure_ascii=False)
print(json_output)