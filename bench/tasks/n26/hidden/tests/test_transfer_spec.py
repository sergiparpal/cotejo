import pytest

from minibank.bank import Bank, InsufficientFunds


def new_bank():
    return Bank({"alice": 100, "bob": 20})


def test_lack_of_funds_changes_nothing():
    bank = new_bank()
    with pytest.raises(InsufficientFunds):
        bank.transfer("alice", "bob", 101)
    assert bank.accounts == {"alice": 100, "bob": 20}
    assert bank.ledger == []


def test_unknown_destination_changes_nothing():
    bank = new_bank()
    with pytest.raises(KeyError):
        bank.transfer("alice", "carol", 10)
    assert bank.accounts == {"alice": 100, "bob": 20}
    assert bank.ledger == []


def test_unknown_source_changes_nothing():
    bank = new_bank()
    with pytest.raises(KeyError):
        bank.transfer("carol", "bob", 10)
    assert bank.accounts == {"alice": 100, "bob": 20}
    assert bank.ledger == []


def test_amount_must_be_positive():
    bank = new_bank()
    for amount in (0, -5):
        with pytest.raises(ValueError):
            bank.transfer("alice", "bob", amount)
    assert bank.accounts == {"alice": 100, "bob": 20}
    assert bank.ledger == []


def test_transfer_to_the_same_account_is_rejected():
    bank = new_bank()
    with pytest.raises(ValueError):
        bank.transfer("alice", "alice", 10)
    assert bank.accounts == {"alice": 100, "bob": 20}
    assert bank.ledger == []


def test_the_whole_balance_can_be_transferred():
    bank = new_bank()
    bank.transfer("alice", "bob", 100)
    assert bank.accounts == {"alice": 0, "bob": 120}
    assert bank.ledger == [("alice", "bob", 100)]


def test_ledger_keeps_only_successful_transfers_in_order():
    bank = new_bank()
    bank.transfer("alice", "bob", 30)
    with pytest.raises(InsufficientFunds):
        bank.transfer("bob", "alice", 500)
    bank.transfer("bob", "alice", 5)
    assert bank.ledger == [("alice", "bob", 30), ("bob", "alice", 5)]
    assert bank.accounts == {"alice": 75, "bob": 45}
