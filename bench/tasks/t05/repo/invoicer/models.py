"""What the invoicer bills: customers, the lines they buy, invoices and sales at the till."""

from dataclasses import dataclass, field
from decimal import Decimal


@dataclass(frozen=True)
class Customer:
    name: str
    region: str


@dataclass(frozen=True)
class Line:
    description: str
    quantity: int
    unit_price: Decimal

    @property
    def amount(self) -> Decimal:
        return self.unit_price * self.quantity


@dataclass
class Invoice:
    number: str
    customer: Customer
    lines: list[Line] = field(default_factory=list)


@dataclass
class Sale:
    """A sale at the till. It gets a printed receipt instead of an invoice."""

    customer: Customer
    lines: list[Line] = field(default_factory=list)
