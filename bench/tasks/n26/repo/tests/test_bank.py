import pytest

from minibank.bank import Bank, InsufficientFunds


def test_deposit_and_withdraw():
    bank = Bank({"alice": 100})
    bank.deposit("alice", 50)
    bank.withdraw("alice", 30)
    assert bank.accounts["alice"] == 120


def test_open_account_twice_raises():
    bank = Bank()
    bank.open_account("alice")
    with pytest.raises(ValueError):
        bank.open_account("alice", 10)
    assert bank.accounts == {"alice": 0}


def test_withdraw_more_than_the_balance_raises():
    bank = Bank({"alice": 100})
    with pytest.raises(InsufficientFunds):
        bank.withdraw("alice", 101)
    assert bank.accounts["alice"] == 100


def test_transfer_moves_money_and_records_it():
    bank = Bank({"alice": 100, "bob": 20})
    bank.transfer("alice", "bob", 70)
    assert bank.accounts == {"alice": 30, "bob": 90}
    assert bank.ledger == [("alice", "bob", 70)]


def test_transfer_without_funds_leaves_the_destination_unchanged():
    bank = Bank({"alice": 100, "bob": 20})
    with pytest.raises(InsufficientFunds):
        bank.transfer("alice", "bob", 150)
    assert bank.accounts["bob"] == 20
