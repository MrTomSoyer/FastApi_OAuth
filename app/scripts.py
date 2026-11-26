# app/scripts.py
import asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from models import User, Role, Right
from auth import hash_password

from config import config

# Движок базы данных
engine = create_async_engine(config.DATABASE_URL)
# Фабрика сессий
Session = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)

async def create_initial_roles(session):
    """Создает базовые роли и права"""

    # --- Права ---
    # Право на чтение своих задач
    right_read_own_todo = Right(
        read=True, write=False, only_own=True, model="Ad"
    )
    # Право на чтение и запись своих задач
    right_read_write_own_todo = Right(
        read=True, write=True, only_own=True, model="Ad"
    )
    # Право на чтение любых задач
    right_read_any_todo = Right(
        read=True, write=False, only_own=False, model="Ad"
    )
    # Право на любые действия с задачами (админское)
    right_full_todo = Right(
        read=True, write=True, only_own=False, model="Ad"
    )
    # Право на любые действия с задачами (админское)
    right_full_todo_user = Right(
        read=True, write=True, only_own=False, model="User"
    )

    session.add_all([right_read_own_todo, right_read_write_own_todo, right_read_any_todo, right_full_todo, right_full_todo_user])
    await session.flush()  # Чтобы получить id созданных прав

    # --- Роли ---
    role_user = Role(name="user")
    role_user.rights = [right_read_own_todo, right_read_write_own_todo]

    role_admin = Role(name="admin")
    role_admin.rights = [right_full_todo, right_full_todo_user]

    session.add_all([role_user, role_admin])
    await session.flush()
    return role_user, role_admin

async def create_user1(session, role_user):
    """Создает тестового пользователя и назначает ему роль user"""
    hashed_pw = hash_password("1234")
    user = User(name="user1", password=hashed_pw, roles=[role_user])
    session.add(user)
    await session.commit()
    print(f"Test user1 created with id: {user.id}")

async def create_user2(session, role_user):
    """Создает тестового пользователя и назначает ему роль user"""
    hashed_pw = hash_password("4321")
    user = User(name="user2", password=hashed_pw, roles=[role_user])
    session.add(user)
    await session.commit()
    print(f"Test user2 created with id: {user.id}")

async def create_admin(session, role_admin):
    """Создает тестового пользователя и назначает ему роль user"""
    hashed_pw = hash_password("admin")
    admin = User(name="admin", password=hashed_pw, roles=[role_admin])
    session.add(admin)
    await session.commit()
    print(f"Test admin created with id: {admin.id}")


async def main():
    async with Session() as session:
        # Проверим, есть ли уже роли, чтобы не создавать дубликаты
        result = await session.execute(select(Role))
        existing_roles = result.unique().scalars().all()
        if not existing_roles:
            print("Creating initial roles...")
            role_user, role_admin = await create_initial_roles(session)
            await create_user1(session, role_user)
            await create_user2(session, role_user)
            await create_admin(session, role_admin)
            await session.commit()
            print("Initial data created.")
        else:
            print("Roles already exist.")

if __name__ == "__main__":
    asyncio.run(main())