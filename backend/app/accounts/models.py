import uuid

from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base

# Owns every invoice until sign-in is added. The first migration creates this user.
LOCAL_USER_ID = uuid.UUID("00000000-0000-0000-0000-000000000001")


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(unique=True)
