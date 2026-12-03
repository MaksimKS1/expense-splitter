from pydantic import BaseModel, Field, field_validator


class CreateGroupRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, examples=["Поездка на выходные"])
    members: list[str] = Field(..., min_length=2, examples=[["Иван", "Анна", "Пётр"]])

    @field_validator("members")
    @classmethod
    def validate_members(cls, value: list[str]) -> list[str]:
        cleaned = [m.strip() for m in value if m.strip()]
        unique = list(dict.fromkeys(cleaned))
        if len(unique) < 2:
            raise ValueError("В группе должно быть минимум 2 уникальных участника")
        return unique


class AddExpenseRequest(BaseModel):
    payer: str = Field(..., min_length=1, examples=["Иван"])
    amount: float = Field(..., gt=0, examples=[3000.0])
    description: str = Field(..., min_length=1, max_length=200, examples=["Отель"])
    participants: list[str] | None = Field(
        default=None,
        description="На кого делится трата. Если null — на всех участников группы.",
        examples=[["Иван", "Анна", "Пётр"]],
    )


class SettlementRequest(BaseModel):
    from_member: str = Field(..., min_length=1, examples=["Анна"])
    to_member: str = Field(..., min_length=1, examples=["Иван"])
    amount: float = Field(..., gt=0, examples=[1000.0])


class Expense(BaseModel):
    id: int
    payer: str
    amount: float
    description: str
    participants: list[str]


class Settlement(BaseModel):
    id: int
    from_member: str
    to_member: str
    amount: float


class TransferRecommendation(BaseModel):
    from_member: str
    to_member: str
    amount: float


class GroupSummary(BaseModel):
    id: int
    name: str
    members: list[str]
    expenses: list[Expense]
    settlements: list[Settlement]
    total_spent: float
    balances: dict[str, float]
    transfers: list[TransferRecommendation]
