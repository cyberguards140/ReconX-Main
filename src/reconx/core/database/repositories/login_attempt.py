from reconx.core.database.models import LoginAttempt
from reconx.core.database.repositories.base import BaseRepository


class LoginAttemptRepository(BaseRepository[LoginAttempt]):
    pass


login_attempt_repo = LoginAttemptRepository(LoginAttempt)
