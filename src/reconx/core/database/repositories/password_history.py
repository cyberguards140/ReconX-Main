from reconx.core.database.models import PasswordHistory
from reconx.core.database.repositories.base import BaseRepository


class PasswordHistoryRepository(BaseRepository[PasswordHistory]):
    pass


password_history_repo = PasswordHistoryRepository(PasswordHistory)
