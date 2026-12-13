from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.OperationResponse import OperationResponse as R


class Account:
    def __init__(self, login: str):
        self.storage: IAccountDataSource | None = None
        self.login = login
        self.active_session: int | None = None

    def get_login(self) -> str:
        return self.login

    def get_active_session(self) -> int | None:
        return self.active_session

    def init_data_storage(self, accounts_data: IAccountDataSource) -> None:
        self.storage = accounts_data

    @staticmethod
    def _checked(response: R, *, withdrawal: bool = False) -> R:
        if response.code in (R.CONNECTION_ERROR, R.NOT_LOGGED, R.INCORRECT_SESSION):
            return R(response.code)
        if response.code == R.UNDEFINED_ERROR:
            return response
        has_balance = response.code == R.SUCCEED or (
            withdrawal and response.code == R.NO_MONEY
        )
        if has_balance and isinstance(response.body, float):
            return response
        return R(R.INCORRECT_RESPONSE, response)

    def withdraw(self, amount: float) -> R:
        if self.storage is None:
            return R.CONNECTION_ERROR_RESPONSE
        if self.active_session is None:
            return R.NOT_LOGGED_RESPONSE
        response = self.storage.withdraw(self.login, self.active_session, amount)
        return self._checked(response, withdrawal=True)

    def deposit(self, amount: float) -> R:
        if self.storage is None:
            return R.CONNECTION_ERROR_RESPONSE
        if self.active_session is None:
            return R.NOT_LOGGED_RESPONSE
        response = self.storage.deposit(self.login, self.active_session, amount)
        return self._checked(response)

    def get_balance(self) -> R:
        if self.storage is None:
            return R.CONNECTION_ERROR_RESPONSE
        if self.active_session is None:
            return R.NOT_LOGGED_RESPONSE
        response = self.storage.get_balance(self.login, self.active_session)
        return self._checked(response)
