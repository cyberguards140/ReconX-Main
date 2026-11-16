from reconx.core.database.models import Project
from reconx.core.database.repositories.base import BaseRepository


class ProjectRepository(BaseRepository[Project]):
    pass


project_repo = ProjectRepository(Project)
