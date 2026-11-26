# app/services.py
from datetime import datetime, timezone

from asyncpg.exceptions import UniqueViolationError
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

import models
import schemas
from auth import hash_password


async def add_item(
        session: AsyncSession,
        orm_model: type[models.Ad],
        item_data: schemas.CreateAdRequest,
        extra_dict: dict | None = None
) -> models.Ad:
    """
    Универсальная функция для добавления записи в БД.
    """
    values = item_data.model_dump()
    values.update(extra_dict)
    new_item = orm_model(**values)
    session.add(new_item)
    try:
        await session.commit()
        await session.refresh(new_item)
        return new_item
    except IntegrityError as e:
        await session.rollback()
        # Проверяем, является ли ошибка нарушением уникальности (код 23505 для PostgreSQL)
        if isinstance(e.orig, UniqueViolationError) and e.orig.pgcode == '23505':
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Item with such data already exists."
            )
        else:
            # Если это другая ошибка целостности, пробрасываем её дальше
            raise e


async def get_item(
        session: AsyncSession,
        orm_model: type[models.Ad] | type[models.User],
        item_id: int | None = None,
        filters: schemas.AdvertisementFilter | None = None,
):
    if item_id is not None:
        stmt = select(orm_model).where(orm_model.id == item_id)

    else:
        stmt = select(orm_model)

        if filters is not None:
            filter_dict = filters.model_dump(exclude_unset=True)

            for key, value in filter_dict.items():
                column = getattr(orm_model, key)

                if isinstance(value, str):
                    stmt = stmt.where(column.ilike(f"%{value}"))
                else:
                    stmt = stmt.where(column == value)

    result = await session.execute(stmt)

    if item_id is not None:
        item = result.unique().scalar_one_or_none()
    else:
        item = result.unique().scalars().all()

    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{orm_model.__name__} not found"
        )

    return item


async def update_item(
        session: AsyncSession,
        orm_model: type[models.Ad] | type[models.User],
        item_id: int,
        update_data: schemas.UpdateAdRequest | schemas.LoginRequest
) -> models.Ad | type[models.User]:
    item = await get_item(session, orm_model, item_id)

    # Преобразуем update_data в словарь, исключая поля со значением None
    update_dict = update_data.model_dump(exclude_unset=True)

    if "password" in update_dict:
        update_dict["password"] = hash_password(update_dict["password"])

    for key, value in update_dict.items():
        setattr(item, key, value)

    await session.commit()
    await session.refresh(item)
    return item


async def delete_item(
        session: AsyncSession,
        orm_model: type[models.Ad] | type[models.User],
        item_id: int
) -> None:
    """
    Удаляет запись.
    """
    item = await get_item(session, orm_model, item_id)
    await session.delete(item)
    await session.commit()
