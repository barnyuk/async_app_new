import asyncio
import logging

import aiohttp

logger = logging.getLogger(__name__)


class HttpServerClient:
    TIMEOUT = 5

    def __init__(self, timeout_sec: int = TIMEOUT, max_concurrent: int = 5):
        self.timeout = aiohttp.ClientTimeout(total=timeout_sec)
        self.semaphore = asyncio.Semaphore(max_concurrent)

    async def fetch_info(self, token: str, items: list[tuple[str, str]]) -> list[dict | None]:

        async with aiohttp.ClientSession(timeout=self.timeout) as session:
            tasks = [BsnTask(token, session, item, self.semaphore)() for item in items]
            results = await asyncio.gather(*tasks)

            return list(results)


class BsnTask:
    MAP_URL = (
        "https://xn--80atti9b.xn--80ad2a0b1c.xn--90ais/"
        "elitegis/rest/services/TEST/Test1sl/MapServer/4/query"
    )

    OPERATOR_MNC = {
        "A1": "1",
        "BEST": "4",
        "BE_CLOUD": "6",
    }

    def __init__(
        self,
        token: str,
        session: aiohttp.ClientSession,
        item: tuple[str, str],
        semaphore: asyncio.Semaphore,
    ):
        self.token = token
        self.session = session
        self.item = item
        self.semaphore = semaphore

    async def __call__(self) -> dict | None:
        async with self.semaphore:
            try:
                return await self._send_request()

            except TimeoutError:
                logger.warning("Таймаут при запросе БС %s", self.item)

            except aiohttp.ClientError as exc:
                logger.warning("Ошибка сети при запросе БС %s: %s", self.item, exc)


            except Exception as exc:

                logger.error(

                    "Непредвиденная ошибка при запросе БС %s. Тип ошибки: %s",

                    self.item,

                    type(exc).__name__

                )

            return None

    async def _send_request(self) -> dict:
        params = self._prepare_params()

        async with self.session.get(self.MAP_URL, params=params) as response:
            response.raise_for_status()

            return await response.json()

    def _prepare_params(self) -> dict[str, str]:
        operator, bsn_id = self.item

        mnc = self.OPERATOR_MNC.get(operator)

        if mnc is None:
            raise ValueError(f"Неизвестный оператор: {operator}")

        return {
            "f": "json",
            "token": self.token,
            "where": f"mnc = '{mnc}' AND bsn = '{bsn_id}'",
            "returnCountOnly": "false",
            "outFields": "*",
        }
