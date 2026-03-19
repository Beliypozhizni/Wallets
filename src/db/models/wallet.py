from sqlalchemy import (
    BigInteger,
)
from sqlalchemy.orm import Mapped, mapped_column

from src.db.models import Base


class Wallet(Base):
    balance: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
