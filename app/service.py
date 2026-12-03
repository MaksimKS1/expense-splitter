from app.models import (
    AddExpenseRequest,
    CreateGroupRequest,
    Expense,
    GroupSummary,
    Settlement,
    SettlementRequest,
    TransferRecommendation,
)


class ExpenseService:
    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self._groups: dict[int, dict] = {}
        self._next_group_id = 1

    def list_groups(self) -> list[GroupSummary]:
        return [self.get_group(gid) for gid in self._groups]

    def create_group(self, payload: CreateGroupRequest) -> GroupSummary:
        gid = self._next_group_id
        self._next_group_id += 1
        self._groups[gid] = {
            "id": gid,
            "name": payload.name.strip(),
            "members": payload.members,
            "expenses": [],
            "settlements": [],
            "next_expense_id": 1,
            "next_settlement_id": 1,
        }
        return self.get_group(gid)

    def get_group(self, group_id: int) -> GroupSummary:
        group = self._groups.get(group_id)
        if not group:
            raise KeyError(f"Группа {group_id} не найдена")

        balances = self._calculate_balances(group)
        transfers = self._calculate_transfers(balances)
        total_spent = round(sum(e.amount for e in group["expenses"]), 2)

        return GroupSummary(
            id=group["id"],
            name=group["name"],
            members=group["members"],
            expenses=group["expenses"],
            settlements=group["settlements"],
            total_spent=total_spent,
            balances=balances,
            transfers=transfers,
        )

    def add_expense(self, group_id: int, payload: AddExpenseRequest) -> GroupSummary:
        group = self._groups.get(group_id)
        if not group:
            raise KeyError(f"Группа {group_id} не найдена")

        members_set = set(group["members"])
        if payload.payer not in members_set:
            raise ValueError(f"Плательщик '{payload.payer}' не состоит в группе")

        participants = payload.participants or list(group["members"])
        unique_participants = list(dict.fromkeys(participants))
        if not unique_participants:
            raise ValueError("Нужно указать хотя бы одного участника траты")
        for member in unique_participants:
            if member not in members_set:
                raise ValueError(f"Участник '{member}' не состоит в группе")

        expense = Expense(
            id=group["next_expense_id"],
            payer=payload.payer,
            amount=round(payload.amount, 2),
            description=payload.description.strip(),
            participants=unique_participants,
        )
        group["next_expense_id"] += 1
        group["expenses"].append(expense)
        return self.get_group(group_id)

    def add_settlement(self, group_id: int, payload: SettlementRequest) -> GroupSummary:
        group = self._groups.get(group_id)
        if not group:
            raise KeyError(f"Группа {group_id} не найдена")

        members_set = set(group["members"])
        if payload.from_member not in members_set or payload.to_member not in members_set:
            raise ValueError("Оба участника перевода должны состоять в группе")
        if payload.from_member == payload.to_member:
            raise ValueError("Нельзя перевести деньги самому себе")

        settlement = Settlement(
            id=group["next_settlement_id"],
            from_member=payload.from_member,
            to_member=payload.to_member,
            amount=round(payload.amount, 2),
        )
        group["next_settlement_id"] += 1
        group["settlements"].append(settlement)
        return self.get_group(group_id)

    @staticmethod
    def _calculate_balances(group: dict) -> dict[str, float]:
        raw: dict[str, float] = {m: 0.0 for m in group["members"]}

        for expense in group["expenses"]:
            share = expense.amount / len(expense.participants)
            raw[expense.payer] += expense.amount
            for participant in expense.participants:
                raw[participant] -= share

        for settlement in group["settlements"]:
            raw[settlement.from_member] += settlement.amount
            raw[settlement.to_member] -= settlement.amount

        return {member: round(balance, 2) for member, balance in raw.items()}

    @staticmethod
    def _calculate_transfers(balances: dict[str, float]) -> list[TransferRecommendation]:
        debtors = sorted(
            [[name, round(-bal, 2)] for name, bal in balances.items() if bal < -0.01],
            key=lambda x: (-x[1], x[0]),
        )
        creditors = sorted(
            [[name, round(bal, 2)] for name, bal in balances.items() if bal > 0.01],
            key=lambda x: (-x[1], x[0]),
        )

        transfers: list[TransferRecommendation] = []
        i, j = 0, 0
        while i < len(debtors) and j < len(creditors):
            debtor_name, debt = debtors[i]
            creditor_name, credit = creditors[j]
            amount = round(min(debt, credit), 2)

            if amount > 0:
                transfers.append(
                    TransferRecommendation(
                        from_member=debtor_name,
                        to_member=creditor_name,
                        amount=amount,
                    )
                )

            debtors[i][1] = round(debt - amount, 2)
            creditors[j][1] = round(credit - amount, 2)

            if debtors[i][1] <= 0.01:
                i += 1
            if creditors[j][1] <= 0.01:
                j += 1

        return transfers


service = ExpenseService()
