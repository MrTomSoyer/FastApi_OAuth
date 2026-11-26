# app/models.py
import datetime
import uuid
from typing import Literal, List

from sqlalchemy import Column, String, DateTime, func, ForeignKey, Table, Boolean, Uuid, Float
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base

# Создаем тип, который может принимать только строки из списка
ModelName = Literal["User", "Ad", "Role", "Right"]

# Связь пользователя и роли (многие-ко-многим)
user_role_relation = Table(
    "user_role_relation",
    Base.metadata,
    Column("user_id", ForeignKey("user.id"), primary_key=True),  # Используем primary_key для составного ключа
    Column("role_id", ForeignKey("role.id"), primary_key=True)
)

# Связь роли и права (многие-ко-многим)
role_right_relation = Table(
    "role_right_relation",
    Base.metadata,
    Column("role_id", ForeignKey("role.id"), primary_key=True),
    Column("right_id", ForeignKey("right.id"), primary_key=True)
)


class Right(Base):
    __tablename__ = "right"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Может ли писать (создавать/изменять/удалять)
    write: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    # Может ли читать
    read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    # Только свои записи или любые
    only_own: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    # Имя модели. Будет храниться строго одно из значений ModelName
    model: Mapped[ModelName] = mapped_column(String(50), nullable=False)


class Role(Base):
    __tablename__ = "role"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)

    # Связь с правами через промежуточную таблицу
    rights: Mapped[List[Right]] = relationship(
        secondary=role_right_relation,  # Указываем таблицу связи
        lazy="joined"
    )


class User(Base):
    __tablename__ = "user"  # Имя таблицы в БД

    id: Mapped[int] = mapped_column(primary_key=True)  # Первичный ключ
    name: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)  # Имя должно быть уникальным!
    password: Mapped[str] = mapped_column(String(70), nullable=False)  # Хэш пароля

    # Добавляем relationship
    tokens: Mapped[list["Token"]] = relationship(
        "Token",
        back_populates="user",  # Обратная связь в модели Token
        cascade="all, delete-orphan",  # Если удалим юзера, его токены тоже удалятся
        lazy="joined"  # Как подгружать данные (сразу при загрузке юзера)
    )

    roles: Mapped[List[Role]] = relationship(
        secondary=user_role_relation,  # Связь через нашу таблицу
        lazy="joined"
    )

    ads: Mapped[list["Ad"]] = relationship(
        "Ad",
        back_populates="user",
        cascade="all, delete-orphan"
    )


class Token(Base):
    __tablename__ = "token"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Сам токен. Используем тип UUID и генерируем случайное значение по умолчанию прямо в БД
    token: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        server_default=func.gen_random_uuid(),  # Функция PostgreSQL для генерации UUID
        unique=True,  # Токены должны быть уникальны
        nullable=False
    )
    # Время создания
    creation_time: Mapped[datetime.datetime] = mapped_column(
        DateTime,
        server_default=func.now(),  # По умолчанию ставим текущее время на стороне БД
        nullable=False
    )
    # Внешний ключ на пользователя
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id"))
    user: Mapped[User] = relationship(User, back_populates="tokens", lazy="joined")

    @property
    def to_dict(self):
        return {"id": self.id, "token": str(self.token), "creation_time": self.creation_time.isoformat()}


class Ad(Base):
    __tablename__ = "ad"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(50), nullable=False)
    description: Mapped[str] = mapped_column(String(200), nullable=True)
    price : Mapped[float] = mapped_column(Float, nullable=False)
    user: Mapped[User] = relationship(User, lazy="joined")
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    user_id: Mapped[int] = mapped_column(ForeignKey("user.id", ondelete="CASCADE"))

    def to_dict(self):
        """Вспомогательный метод для преобразования ORM-объекта в словарь."""
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description if self.description else "",
            "price": self.price,
            "author": self.user.name,
            "created_at": self.created_at,
        }