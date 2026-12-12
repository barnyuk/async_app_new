import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path


def setup_logging() -> None:

    # Каталог для хранения логов
    project_dir = Path(__file__).resolve().parents[1]
    logs_dir = project_dir / "logs"
    logs_dir.mkdir(exist_ok=True)

    log_file = logs_dir / "app.log"

    # Настраиваем формат сообщений
    log_format = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"

    logging.basicConfig(
        level=logging.INFO,
        format=log_format,
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            # Вывод в консоль
            logging.StreamHandler(),
            # Запись в файл с ротацией
            RotatingFileHandler(
                log_file,
                maxBytes=5 * 1024 * 1024,
                backupCount=3,
                encoding="utf-8",
            ),
        ],
        force=True,
    )
