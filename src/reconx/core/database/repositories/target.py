from reconx.core.database.models import Target
from reconx.core.database.repositories.base import BaseRepository


class TargetRepository(BaseRepository[Target]):
    pass


target_repo = TargetRepository(Target)
