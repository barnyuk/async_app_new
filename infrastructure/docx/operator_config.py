import json

from config.paths import CONFIG_DIR


def load_operators() -> dict[str, dict[str, str]]:
    """Загружает справочник операторов из JSON."""

    config_path = CONFIG_DIR / "operators.json"

    with config_path.open("r", encoding="utf-8") as file:
        return json.load(file)
