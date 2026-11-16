from reconx.core.database.models import RefreshToken
from reconx.core.database.repositories.base import BaseRepository


class RefreshTokenRepository(BaseRepository[RefreshToken]):
    pass


refresh_token_repo = RefreshTokenRepository(RefreshToken)
