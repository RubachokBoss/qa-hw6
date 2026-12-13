from socket import create_connection
from urllib.parse import urlsplit

import requests

from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationResponse import OperationResponse


class ApiClient(IAccountDataSource, IAuthorizationSource):
    def __init__(self, url):
        self.connection_uri = url

    def _post(self, path: str, data: dict[str, object]) -> OperationResponse:
        try:
            response = requests.post(
                f"{self.connection_uri}/{path}", json=data, timeout=10
            )
            response.raise_for_status()
            return OperationResponse.from_string(response.text)
        except (requests.ConnectionError, requests.Timeout) as exc:
            return OperationResponse(OperationResponse.CONNECTION_ERROR, str(exc))
        except requests.RequestException as exc:
            return OperationResponse(OperationResponse.UNDEFINED_ERROR, str(exc))

    def ping(self, host: str, retry_count: int) -> bool:
        url = urlsplit(self.connection_uri)
        port = url.port or (443 if url.scheme == "https" else 80)
        for _ in range(retry_count + 1):
            try:
                with create_connection((host, port), timeout=2):
                    return True
            except OSError:
                continue
        return False

    def withdraw(self, login: str, session: int, balance: float) -> OperationResponse:
        return self._post(
            "account/withdraw", {"login": login, "session": session, "amount": balance}
        )

    def deposit(self, login: str, session: int, balance: float) -> OperationResponse:
        return self._post(
            "account/deposit", {"login": login, "session": session, "amount": balance}
        )

    def get_balance(self, login: str, session: int) -> OperationResponse:
        return self._post("account/balance", {"login": login, "session": session})

    def register(self, login: str, password: str) -> OperationResponse:
        return self._post("register", {"login": login, "password": password})

    def login(self, login: str, password: str) -> OperationResponse:
        return self._post("login", {"login": login, "password": password})

    def logout(self, login: str, active_session: int) -> OperationResponse:
        return self._post("account/logout", {"login": login, "session": active_session})
