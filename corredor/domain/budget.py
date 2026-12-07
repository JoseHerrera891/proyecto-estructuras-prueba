"""Money handling that never goes negative."""


class InsufficientFunds(Exception):
    pass


class Budget:
    """Tracks available and reserved money separately.

    available: free to spend or reserve.
    reserved: set aside for an accepted operation not yet completed.
    """

    def __init__(self, initial):
        if initial < 0:
            raise ValueError("initial budget must be non-negative")
        self.available = initial
        self.reserved = 0
        self.earned = 0
        self.spent = 0

    def can_afford(self, amount):
        return 0 <= amount <= self.available

    def spend(self, amount):
        if not self.can_afford(amount):
            raise InsufficientFunds(f"need {amount}, have {self.available}")
        self.available -= amount
        self.spent += amount

    def reserve(self, amount):
        if not self.can_afford(amount):
            raise InsufficientFunds(f"need {amount}, have {self.available}")
        self.available -= amount
        self.reserved += amount

    def commit(self, amount):
        """Turn reserved money into an actual expense."""
        if amount > self.reserved:
            raise ValueError("committing more than reserved")
        self.reserved -= amount
        self.spent += amount

    def release(self, amount):
        """Give reserved money back to the available pool."""
        if amount > self.reserved:
            raise ValueError("releasing more than reserved")
        self.reserved -= amount
        self.available += amount

    def earn(self, amount):
        self.available += amount
        self.earned += amount
