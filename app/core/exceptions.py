
class DomainError(Exception):
    """Base class for all business-rule violations."""

    status_code: int = 400
    detail: str = "Bad request"

    def __init__(self, detail: str | None = None) -> None:
        super().__init__(detail or self.detail)
        if detail:
            self.detail = detail


class NotFoundError(DomainError):
    status_code = 404
    detail = "Resource not found"


class PermissionDeniedError(DomainError):
    status_code = 403
    detail = "You do not have permission to perform this action"


class ConflictError(DomainError):
    status_code = 409
    detail = "Conflict"


class AuthError(DomainError):
    status_code = 401
    detail = "Could not validate credentials"
