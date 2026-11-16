from reconx.core.database.models import Scan
from reconx.core.database.repositories.base import BaseRepository


class ScanRepository(BaseRepository[Scan]):
    pass


scan_repo = ScanRepository(Scan)
