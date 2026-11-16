from reconx.core.database.models import Finding
from reconx.core.database.repositories.base import BaseRepository


class FindingRepository(BaseRepository[Finding]):
    pass


finding_repo = FindingRepository(Finding)
