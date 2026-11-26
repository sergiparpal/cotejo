"""Accounts held in whole cents, and the ledger of the transfers between them."""


class InsufficientFunds(Exception):
    """An account does not hold enough money for a withdrawal."""


class Bank:
    def __init__(self, balances: dict[str, int] | None = None) -> None:
        self.accounts: dict[str, int] = dict(balances or {})
        self.ledger: list[tuple[str, str, int]] = []

    def open_account(self, account: str, balance: int = 0) -> None:
        if account in self.accounts:
            raise ValueError(f"account {account!r} already exists")
        self.accounts[account] = balance

    def deposit(self, account: str, amount: int) -> None:
        if amount <= 0:
            raise ValueError("the amount must be positive")
        self.accounts[account] += amount

    def withdraw(self, account: str, amount: int) -> None:
        if amount <= 0:
            raise ValueError("the amount must be positive")
        if self.accounts[account] < amount:
            raise InsufficientFunds(f"{account} holds {self.accounts[account]}, the withdrawal needs {amount}")
        self.accounts[account] -= amount

    def transfer(self, src: str, dst: str, amount: int) -> None:
        """Move amount from src to dst and record the transfer in the ledger."""
        self.deposit(dst, amount)
        self.withdraw(src, amount)
        self.ledger.append((src, dst, amount))
