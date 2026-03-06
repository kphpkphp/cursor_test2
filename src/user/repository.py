from abc import ABC, abstractmethod


class UserRepository(ABC):
    @abstractmethod
    async def exists_by_username(self, username: str) -> bool:
        ...

    @abstractmethod
    async def create(self, phone: str, username: str, password_hash: str) -> None:
        ...


class PseudoUserRepository(UserRepository):
    """TODO: 接入 DB，替换为真实持久化"""

    async def exists_by_username(self, username: str) -> bool:
        return False

    async def create(self, phone: str, username: str, password_hash: str) -> None:
        pass
