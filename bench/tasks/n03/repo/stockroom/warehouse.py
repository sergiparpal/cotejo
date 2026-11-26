"""Stock levels of the warehouse and the reservations of open orders."""

from itertools import count


class InsufficientStock(Exception):
    """A reservation asks for more units than the warehouse can give."""


class Warehouse:
    """The units of each SKU in stock, and the reservations made on them."""

    def __init__(self) -> None:
        self._stock: dict[str, int] = {}
        self._reservations: dict[int, tuple[str, int]] = {}
        self._ids = count(1)

    def add_stock(self, sku: str, qty: int) -> None:
        """Receive qty units of sku."""
        if qty <= 0:
            raise ValueError(f"cannot add {qty} units of {sku}")
        self._stock[sku] = self._stock.get(sku, 0) + qty

    def reserve(self, sku: str, qty: int) -> int:
        """Reserve qty units of sku for an order and return the reservation's id."""
        if qty > self._stock.get(sku, 0):
            raise InsufficientStock(f"{sku}: {qty} units requested")
        reservation_id = next(self._ids)
        self._reservations[reservation_id] = (sku, qty)
        return reservation_id

    def release(self, reservation_id: int) -> None:
        """Cancel a reservation, so that its units can be reserved again."""
        self._reservations.pop(reservation_id, None)

    def available(self, sku: str) -> int:
        """The units of sku that can still be reserved."""
        reserved = sum(qty for reserved_sku, qty in self._reservations.values() if reserved_sku == sku)
        return self._stock.get(sku, 0) - reserved
