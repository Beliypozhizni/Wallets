import uuid

from pydantic import BaseModel, ConfigDict, Field

from . import OperationType


class Operation(BaseModel):
    operation_type: OperationType
    amount: int = Field(gt=0)


class WalletRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    balance: int
