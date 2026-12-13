from collections import deque
from threading import Lock
from typing import Optional

from ru.hse.Account import Account
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse


class AccountManager:
    def __init__(
        self, serv: IAuthorizationSource, server_accounts_data: IAccountDataSource
    ):
        self.exceptions_list: deque[OperationException] = deque()
        self.accounts_lock = Lock()
        self.exceptions_lock = Lock()
        self.active_accounts: dict[str, Account] = {}
        self.init(serv, server_accounts_data)

    def init(
        self, auth_source: IAuthorizationSource, data_source: IAccountDataSource
    ) -> None:
        if hasattr(self, "server_auth_data"):
            raise OperationException(OperationResponse.ALREADY_INITIATED_RESPONSE)
        if not auth_source or not data_source:
            raise OperationException(OperationResponse.NULL_ARGUMENT_EXCEPTION)
        self.server_auth_data = auth_source
        self.server_accounts_data = data_source

    @staticmethod
    def get_encoded_password(password: str | None = None) -> Optional[str]:
        return f"encoded_{password}" if password else None

    def register(self, login: str, password: str) -> Account | None:
        return self._authenticate(login, password, registering=True)

    def login(self, login: str, password: str) -> Account | None:
        return self._authenticate(login, password, registering=False)

    def _authenticate(
        self, login: str, password: str, *, registering: bool
    ) -> Account | None:
        encoded = self.get_encoded_password(password)
        if not login or encoded is None:
            self.register_exception(
                OperationException(OperationResponse.NULL_ARGUMENT_EXCEPTION)
            )
            return None
        with self.accounts_lock:
            active = self.active_accounts.get(login)
            if active:
                error = (
                    OperationResponse.ALREADY_INITIATED_RESPONSE
                    if registering
                    else OperationResponse(
                        OperationResponse.ALREADY_LOGGED, active.active_session
                    )
                )
                self.register_exception(OperationException(error))
                return None
            request = self.call_register if registering else self.call_login
            response = request(login, encoded)
            if response.code != OperationResponse.SUCCEED:
                self.register_exception(OperationException(response))
                return None
            account = response.body
            self.active_accounts[login] = account
            return account

    def call_register(self, login: str, password: str) -> OperationResponse:
        response = self.server_auth_data.register(login, password)
        return self._session(login, response, registering=True)

    def call_login(self, login: str, password: str) -> OperationResponse:
        response = self.server_auth_data.login(login, password)
        return self._session(login, response, registering=False)

    def _session(
        self, login: str, response: OperationResponse, *, registering: bool
    ) -> OperationResponse:
        errors = {
            OperationResponse.CONNECTION_ERROR,
            OperationResponse.UNDEFINED_ERROR,
            OperationResponse.ALREADY_LOGGED,
        }
        errors.add(
            OperationResponse.ALREADY_INITIATED
            if registering
            else OperationResponse.NO_USER_INCORRECT_PASSWORD
        )
        if response.code in errors:
            return response
        session = response.body
        if response.code != OperationResponse.SUCCEED or type(session) is not int:
            return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)
        if registering and session == 0:
            return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)
        account = Account(login)
        account.active_session = session
        account.init_data_storage(self.server_accounts_data)
        return OperationResponse(OperationResponse.SUCCEED, account)

    def call_logout(self, account: Account) -> OperationResponse:
        session = account.get_active_session()
        if not session:
            return OperationResponse.NOT_LOGGED_RESPONSE
        response = self.server_auth_data.logout(account.get_login(), session)
        if response.code in (
            OperationResponse.SUCCEED,
            OperationResponse.CONNECTION_ERROR,
            OperationResponse.UNDEFINED_ERROR,
            OperationResponse.NOT_LOGGED,
            OperationResponse.INCORRECT_SESSION,
        ):
            return response
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def logout(self, account: Account) -> bool:
        if not account or not account.get_login():
            self.register_exception(
                OperationException(OperationResponse.NULL_ARGUMENT_EXCEPTION)
            )
            return False
        with self.accounts_lock:
            login = account.get_login()
            active = self.active_accounts.get(login)
            if not active:
                self.register_exception(
                    OperationException(OperationResponse.NOT_LOGGED_RESPONSE)
                )
                return False
            response = self.call_logout(active)
            if response.code == OperationResponse.SUCCEED:
                del self.active_accounts[login]
                return True
            self.register_exception(OperationException(response))
            return False

    def register_exception(self, exception: OperationException):
        with self.exceptions_lock:
            self.exceptions_list.append(exception)

    def get_exceptions(self) -> list[OperationException]:
        with self.exceptions_lock:
            return list(self.exceptions_list)  # Return a copy to avoid modification
