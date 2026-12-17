import asyncio
import json

from infrastructure.server.client import HttpServerClient

if __name__ == '__main__':
    client = HttpServerClient()

    token_ = 'cd6ad014a8714c12acec1188b3062a37'

    user = asyncio.run(client.fetch_info(token_, [("BE_CLOUD", "712242")]))


    json_output = json.dumps(user, indent=4, ensure_ascii=False)
    print(json_output)
