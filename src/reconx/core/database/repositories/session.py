from reconx.core.database.models import Session
from reconx.core.database.repositories.base import BaseRepository


class SessionRepository(BaseRepository[Session]):
    pass


session_repo = SessionRepository(Session)
