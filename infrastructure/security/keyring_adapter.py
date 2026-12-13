import keyring

from application.ports.credentials_port import CredentialsPort

class KeyringAdapter(CredentialsPort):

    CREDENTIALS_SERVICE = "protocol_app.credentials"
    PREFERENCES_SERVICE = "protocol_app.preferences"
    LAST_USERNAME_KEY = "last_username"

    def save_credentials(self, username: str, password: str) -> None:

        keyring.set_password(
            self.CREDENTIALS_SERVICE,
            username,
            password
        )

        keyring.set_password(
            self.PREFERENCES_SERVICE,
            self.LAST_USERNAME_KEY,
            username
        )

    def get_credentials(self) -> tuple[str, str] | None:

        username = keyring.get_password(
            self.PREFERENCES_SERVICE,
            self.LAST_USERNAME_KEY
        )

        if username is None:
            return None

        password = keyring.get_password(
            self.CREDENTIALS_SERVICE,
            username
        )

        if password is None:
            return None

        return username, password

    def delete_credentials(self) -> None:

        username = keyring.get_password(
            self.PREFERENCES_SERVICE,
            self.LAST_USERNAME_KEY
        )

        if username is None:
            return

        password = keyring.get_password(
            self.CREDENTIALS_SERVICE,
            username
        )

        if password is not None:
            keyring.delete_password(
                self.CREDENTIALS_SERVICE,
                username
            )

        keyring.delete_password(
            self.PREFERENCES_SERVICE,
            self.LAST_USERNAME_KEY
        )