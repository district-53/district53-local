from errors import NotFound, ValidationError
from repositories import knight_repo


def get_balance(user_id):
    balance = knight_repo.get_balance(user_id)
    if balance is None:
        raise NotFound("Knight not found")
    return balance


def add_gold(user_id, amount):
    if not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0:
        raise ValidationError("Amount must be a positive integer")

    if knight_repo.get_knight(user_id) is None:
        raise NotFound("Knight not found")

    return knight_repo.add_gold(user_id, amount)


def spend_gold(user_id, amount):
    if not isinstance(amount, int) or isinstance(amount, bool) or amount < 0:
        raise ValidationError("Amount must be a non-negative integer")

    old_balance = get_balance(user_id)
    new_balance = knight_repo.spend_gold(user_id, amount)

    if old_balance - new_balance != amount:
        raise ValidationError("Not enough gold")

    return new_balance
