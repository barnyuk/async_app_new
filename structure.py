TOKEN_URL = "https://xn--80atti9b.xn--80ad2a0b1c.xn--90ais/elitegis/tokens/generateToken/"

# project/
# │
# ├──config/
# |   └──paths.py
# ├── domain/                         # Бизнес-модели
# │   └── models/
# │       └── protocol_data.py        # ProtocolData (dataclass)
# │
# ├── application/                    # Сценарии приложения
# │   │
# │   ├── ports/                      # Интерфейсы внешних компонентов
# │   │   ├── server_port.py          # Интерфейс взаимодействия с сервером
# │   │   └── docx_port.py             # Интерфейс генерации документов
# │   │
# │   ├── use_cases/                  # Бизнес-сценарии
# │   │   └── generate_protocols.py   # Формирование протоколов
# │   │
# │   ├── orchestrators/              # Координация сценариев
# │   │   └── generate_protocols_orchestrator.py
# │   │
# │   └── models/
# │       └── source_data.py           # SourceData (Pydantic)
# │
# ├── infrastructure/                 # Реализация внешних взаимодействий
# │   │
# │   ├── server/
# │   │   ├── client.py               # Взаимодействие с сервером
# │   │   ├── request_handler.py      # Обработка запросов и ответов
# │   │   └── server_adapter.py        # Реализация ServerPort
# │   │
# │   └── docx/
# │       ├── docx_adapter.py          # Реализация DocxPort
# │       └── generators/              # Генераторы документов
# │
# ├── presentation/                   # Пользовательский интерфейс
# │   └── ui/
# │       ├── ...
# │       └── ...
# │
# ├── tests/
#       └── application/
#           └── services/
#           └── use_cases/
#       └── infrastructure/
#           └── server/

# └── main.py                         # Точка входа приложения
