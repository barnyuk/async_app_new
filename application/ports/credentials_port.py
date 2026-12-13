from typing import Protocol


class CredentialsPort(Protocol):

    def save_credentials(
        self,
        username: str,
        password: str
    ) -> None:
        ...

    def get_credentials(
        self
    ) -> tuple[str, str] | None:
        ...

    def delete_credentials(self) -> None:
        ...