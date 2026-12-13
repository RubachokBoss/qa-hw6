import base64
from typing import Any

from javaobj import JavaClass, JavaObject, JavaString, dumps, loads


class JavaNumber(JavaObject):
    value: int | float


def _number(value: int | float) -> JavaObject:
    # Идентификаторы serialVersionUID стандартных классов Java.
    parent = JavaClass()
    parent.name = "java.lang.Number"
    parent.serialVersionUID = -8742448824652078965
    parent.flags = 2
    cls = JavaClass()
    cls.superclass = parent
    cls.flags = 2
    cls.fields_names = ["value"]
    if isinstance(value, int):
        cls.name = "java.lang.Long"
        cls.serialVersionUID = 4290774380558885855
        cls.fields_types = [JavaString("J")]
    else:
        cls.name = "java.lang.Double"
        cls.serialVersionUID = -9172774392245257468
        cls.fields_types = [JavaString("D")]
    result = JavaNumber()
    result.classdesc = cls
    result.value = value
    return result


class OperationResponse:
    # Константы кодов
    SUCCEED = 0
    ALREADY_LOGGED = 1
    NOT_LOGGED = 2
    NO_USER_INCORRECT_PASSWORD = 3
    INCORRECT_RESPONSE = 4
    UNDEFINED_ERROR = 5
    INCORRECT_SESSION = 6
    NO_MONEY = 7
    ENCODING_ERROR = 8
    ALREADY_INITIATED = 9
    NULL_ARGUMENT = 10
    CONNECTION_ERROR = 11

    # Предопределенные экземпляры
    NOT_LOGGED_RESPONSE: "OperationResponse"
    ALREADY_INITIATED_RESPONSE: "OperationResponse"
    NULL_ARGUMENT_EXCEPTION: "OperationResponse"
    CONNECTION_ERROR_RESPONSE: "OperationResponse"

    def __init__(self, code: int, body: Any = None):
        self.code = code
        self.body = body

    def to_result_string(self) -> str:
        sb = str(self.code)
        if self.body is not None:
            if isinstance(self.body, OperationResponse):
                sb += "|3|" + self.body.to_result_string()
            elif isinstance(self.body, str):
                sb += "|1|" + self.body
            else:
                sb += "|2|" + self._response_to_string(self.body)
        return sb

    @classmethod
    def from_string(cls, string: str) -> "OperationResponse":
        parts = string.split("|", 2)
        try:
            code = int(parts[0])
            if len(parts) == 1 and code >= 0:
                return cls(code)
            _, mode, payload = parts
            if mode == "1":
                return cls(code, payload)
            if mode == "2":
                return cls(code, cls._response_from_string(payload))
            if mode == "3":
                return cls(code, cls.from_string(payload))
        except (ValueError, RuntimeError):
            return cls(cls.UNDEFINED_ERROR, string)
        return cls(cls.UNDEFINED_ERROR, string)

    @classmethod
    def code_to_error_message(cls, code: int) -> str:
        messages = {
            cls.SUCCEED: "SUCCEED",
            cls.ALREADY_LOGGED: "ALREADY LOGGED OR REGISTERED",
            cls.NOT_LOGGED: "NOT LOGGED",
            cls.NO_USER_INCORRECT_PASSWORD: "INCORRECT PASSWORD OR NO SUCH USER",
            cls.INCORRECT_RESPONSE: "INCORRECT RESPONCE",
            cls.UNDEFINED_ERROR: "UNDEFINED ERROR",
            cls.INCORRECT_SESSION: "INCORRECT SESSION NUMBER",
            cls.NO_MONEY: "NOT ENOUGH MONEYS ON BALANCE",
            cls.ENCODING_ERROR: "ENCODING CANNOT BE MADE",
            cls.ALREADY_INITIATED: "ACCOUNT WAS ALREADY INITIATED",
            cls.NULL_ARGUMENT: "Null argument is prohibited",
            cls.CONNECTION_ERROR: "No connection to server",
        }
        return messages.get(code, f"CODE_{code}")

    def __str__(self) -> str:
        sb = self.code_to_error_message(self.code)
        if self.body is not None:
            sb += f"[{str(self.body)}]"
        return sb

    @staticmethod
    def _response_to_string(obj: Any) -> str:
        if not isinstance(obj, (int, float)):
            raise TypeError("Mode 2 requires a number")
        return base64.b64encode(dumps(_number(obj))).decode("ascii")

    @staticmethod
    def _response_from_string(string: str) -> int | float:
        try:
            value = loads(base64.b64decode(string, validate=True)).value
        except Exception as exc:
            raise RuntimeError("Invalid Java number") from exc
        if not isinstance(value, (int, float)):
            raise ValueError("Expected a numeric response")
        return value


OperationResponse.NOT_LOGGED_RESPONSE = OperationResponse(
    OperationResponse.NOT_LOGGED, None
)
OperationResponse.ALREADY_INITIATED_RESPONSE = OperationResponse(
    OperationResponse.ALREADY_INITIATED, None
)
OperationResponse.NULL_ARGUMENT_EXCEPTION = OperationResponse(
    OperationResponse.NULL_ARGUMENT, None
)
OperationResponse.CONNECTION_ERROR_RESPONSE = OperationResponse(
    OperationResponse.CONNECTION_ERROR, None
)
