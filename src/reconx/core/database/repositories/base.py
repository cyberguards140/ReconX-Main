from typing import Any, Generic, TypeVar

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from reconx.core.database.base import BaseModel

ModelType = TypeVar("ModelType", bound=BaseModel)


class BaseRepository(Generic[ModelType]):
    def __init__(self, model: type[ModelType]):
        self.model = model

    async def get(self, db: AsyncSession, obj_id: Any = None, id: Any = None) -> ModelType | None:
        target_id = obj_id if obj_id is not None else id
        result = await db.execute(select(self.model).filter(self.model.id == target_id))
        return result.scalars().first()

    async def get_multi(
        self, db: AsyncSession, *, skip: int = 0, limit: int = 100
    ) -> list[ModelType]:
        result = await db.execute(select(self.model).offset(skip).limit(limit))
        return list(result.scalars().all())

    async def create(self, db: AsyncSession, *, obj_in: dict) -> ModelType:
        valid_cols = (
            {c.name for c in self.model.__table__.columns}
            if hasattr(self.model, "__table__")
            else set()
        )
        clean_in = {k: v for k, v in obj_in.items() if not valid_cols or k in valid_cols}
        db_obj = self.model(**clean_in)
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    async def update(self, db: AsyncSession, *, db_obj: ModelType, obj_in: dict) -> ModelType:
        valid_cols = (
            {c.name for c in self.model.__table__.columns}
            if hasattr(self.model, "__table__")
            else set()
        )
        for field, value in obj_in.items():
            if not valid_cols or field in valid_cols:
                setattr(db_obj, field, value)
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    async def delete(
        self, db: AsyncSession, *, obj_id: Any = None, id: Any = None
    ) -> ModelType | None:
        target_id = obj_id if obj_id is not None else id
        obj = await self.get(db, obj_id=target_id)
        if obj:
            await db.delete(obj)
            await db.commit()
        return obj
