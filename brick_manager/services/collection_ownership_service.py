"""Read-time ownership guarantees without changing recorded inventory counts."""

from models import User_Set
from sqlalchemy import case, func


def effective_owned_quantity(model):
    """Use with a query joined to User_Set; sealed copies are fully owned."""
    return case(
        (User_Set.status == "sealed", model.quantity),
        else_=func.coalesce(model.have_quantity, 0),
    )
