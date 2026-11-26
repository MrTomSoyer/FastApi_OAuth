from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field
from typing_extensions import Annotated


class LoginRequest(BaseModel):
    name: str
    password: str


# Схема для ответа с токеном (пока просто id и сам токен)
class LoginResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    token: UUID


# Схема для запроса на создание пользователя
class CreateUserRequest(LoginRequest):
    pass


# Универсальная схема для ответа с ID
class IdResponse(BaseModel):
    id: int


# Универсальная схема для ответа с ID
class UpdateUserResponse(BaseModel):
    id: int
    name: str


class AdvertisementBase(BaseModel):
    title: str
    description: str
    price: Annotated[float, Field(gt=0)]


class AdvertisementFilter(BaseModel):
    title: str | None = None
    description: str | None = None
    price: Annotated[float| None, Field(gt=0)] = None


class CreateAdRequest(AdvertisementBase):
    pass


class GetAdResponse(AdvertisementBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


class CreateAdResponse(GetAdResponse):
    pass

class UpdateAdRequest(BaseModel):
    title: str | None = None
    description: str | None = None
    price: Annotated[float| None, Field(gt=0)] = None


class UpdateAdResponse(GetAdResponse):
    pass


class OKResponse(BaseModel):
    status: str = "ok"