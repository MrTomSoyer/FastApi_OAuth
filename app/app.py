# app/app.py
from typing import Annotated
from fastapi import FastAPI, Depends, Query, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

import schemas
from dependencies import get_db_session
from lifespan import lifespan
from services import add_item, get_item, update_item, delete_item
from auth import check_password, hash_password, check_token, check_object_access
from models import User, Token, Ad

app = FastAPI(
    title="My Ad App",
    description="This is a very simple Ad application API",
    version="0.0.1",
    lifespan=lifespan
)

# Создаём тип для зависимости сессии
SessionDep = Annotated[AsyncSession, Depends(get_db_session)]
TokenDep = Annotated[Token, Depends(check_token)]

@app.post("/advertisement", response_model=schemas.CreateAdResponse, summary="Создать новое объявление")
async def create_ad(
        ad_data: schemas.CreateAdRequest,
        session: SessionDep,
        token: TokenDep
):
    access = await check_object_access(token.user, Ad, session, need_write=True)
    if not access:
        raise HTTPException(status_code=403, detail="Forbidden")

    new_ad = await add_item(session, Ad, ad_data, extra_dict={"user_id":token.user_id})
    return schemas.CreateAdResponse(**new_ad.to_dict())


@app.get("/advertisement/{advertisement_id}", response_model=schemas.GetAdResponse, summary="Получить объявление по ID")
async def get_ad(
        advertisement_id: int,
        session: SessionDep
):
    ad = await get_item(session, Ad, advertisement_id)
    # Преобразуем ORM-модель в словарь и затем в Pydantic-схему
    return schemas.GetAdResponse(**ad.to_dict())


@app.get("/advertisement", response_model=list[schemas.GetAdResponse], summary="Получить объявление по полям объявления")
async def get_ad(
        filters: Annotated[schemas.AdvertisementFilter, Query()],
        session: SessionDep
):
    ads = await get_item(session, Ad, filters=filters)
    return [
        schemas.GetAdResponse.model_validate(ad)
        for ad in ads
    ]


@app.patch("/advertisement/{advertisement_id}", response_model=schemas.UpdateAdResponse, summary="Обновить объъявление")
async def update_ad(
        advertisement_id: int,
        update_data: schemas.UpdateAdRequest,
        session: SessionDep,
        token: TokenDep
):
    ad = await get_item(session, Ad, advertisement_id)

    access = await check_object_access(token.user, ad, session, need_write=True)
    if not access:
        raise HTTPException(status_code=403, detail="Forbidden")

    updated_ad = await update_item(session, Ad, advertisement_id, update_data)
    return schemas.UpdateAdResponse(**updated_ad.to_dict())


@app.delete("/advertisement/{advertisement_id}", response_model=schemas.OKResponse, summary="Удалить объъявление")
async def delete_ad(
        advertisement_id: int,
        session: SessionDep,
        token: TokenDep
):
    ad = await get_item(session, Ad, advertisement_id)

    access = await check_object_access(token.user, ad, session, need_write=True)
    if not access:
        raise HTTPException(status_code=403, detail="Forbidden")

    await delete_item(session, Ad, advertisement_id)
    return schemas.OKResponse()


@app.post("/user", response_model=schemas.IdResponse)
async def create_user(
    user_data: schemas.CreateUserRequest,
    db_session: SessionDep
):
    # Хэшируем пароль
    hashed_password = hash_password(user_data.password)

    # Создаем объект пользователя
    new_user = User(name=user_data.name, password=hashed_password)
    db_session.add(new_user)
    try:
        await db_session.commit()
    except IntegrityError:
        raise HTTPException(status_code=400, detail="Username already exists")
    await db_session.refresh(new_user)

    return {"id": new_user.id}


@app.post("/login", response_model=schemas.LoginResponse)
async def login(
    login_data: schemas.LoginRequest,
    db_session: SessionDep
):
    # 1. Ищем пользователя по имени
    query = select(User).where(User.name == login_data.name)
    user = await db_session.scalar(query)

    # 2. Если пользователь не найден
    if user is None:
        raise HTTPException(status_code=401, detail="Incorrect username or password")

    # 3. Проверяем пароль
    if not check_password(login_data.password, user.password):
        raise HTTPException(status_code=401, detail="Incorrect username or password")

    # 4. Если всё ок, создаем токен
    new_token = Token(user=user)
    db_session.add(new_token)
    await db_session.commit()
    await db_session.refresh(new_token)  # Обновляем объект, чтобы получить сгенерированные поля (токен, время)

    return new_token  # FastAPI автоматически преобразует в схему LoginResponse


@app.get("/user/{user_id}", response_model=schemas.UpdateUserResponse, summary="Получить пользователя по ID")
async def get_user(
        user_id: int,
        session: SessionDep
):
    user = await get_item(session, User, user_id)
    return {"id": user.id, "name": user.name}


@app.patch("/user/{user_id}", response_model=schemas.UpdateUserResponse, summary="Обновить пользователя")
async def update_user(
        user_id: int,
        update_data: schemas.LoginRequest,
        session: SessionDep,
        token: TokenDep
):
    access = await check_object_access(token.user, User, session, need_write=True)
    if token.user_id != user_id and not access:
        raise HTTPException(status_code=403, detail="Forbidden")

    updated_user = await update_item(session, User, user_id, update_data)


    return {"id": updated_user.id, "name": updated_user.name}


@app.delete("/user/{user_id}", response_model=schemas.OKResponse, summary="Удалить пользователя")
async def delete_user(
        user_id: int,
        session: SessionDep,
        token: TokenDep
):
    access = await check_object_access(token.user, User, session, need_write=True)
    if token.user_id != user_id and not access:
        raise HTTPException(status_code=403, detail="Forbidden")

    await delete_item(session, User, user_id)
    return schemas.OKResponse()