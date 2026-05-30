from pydantic import BaseModel, ConfigDict
from typing import Optional
from app.models.enums import AccountType


class AccountCreate(BaseModel):
    code: str
    name: str
    type: AccountType
    parent_id: Optional[int] = None
    is_active: bool = True


class AccountUpdate(BaseModel):
    name: Optional[str] = None
    is_active: Optional[bool] = None


class AccountResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    type: AccountType
    parent_id: Optional[int]
    is_active: bool


class AccountWithBalance(AccountResponse):
    balance: float = 0.0
