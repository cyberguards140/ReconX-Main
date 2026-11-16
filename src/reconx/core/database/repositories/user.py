from reconx.core.database.models import User
from reconx.core.database.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    pass


user_repo = UserRepository(User)
