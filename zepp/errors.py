class ZeppError(Exception):
    pass


class CredentialsError(ZeppError):
    pass


class AuthError(ZeppError):
    pass


class NetworkError(ZeppError):
    pass


class ApiError(ZeppError):
    def __init__(self, status: int, body: str) -> None:
        super().__init__(f"HTTP {status}: {body[:300]}")
        self.status = status
        self.body = body


class UnexpectedResponseError(ZeppError):
    pass
