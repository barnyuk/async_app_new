from application.ports.auth_port import AuthPort
from application.ports.credentials_port import CredentialsPort


class BaseAuthUseCase:

    def __init__(
        self,
        auth_port: AuthPort,
        credentials_port: CredentialsPort
    ):
        self.auth_port = auth_port
        self.credentials_port = credentials_port


