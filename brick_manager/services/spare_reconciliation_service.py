"""Prioritize model requirements using already counted spares of the same copy."""

from collections import defaultdict

from models import User_Parts, User_Set, UserMinifigurePart, db
from sqlalchemy import func, or_, select, update
from sqlalchemy.engine import CursorResult
from sqlalchemy.orm.exc import StaleDataError

PART_MODELS = {"regular": User_Parts, "minifig": UserMinifigurePart}


def plan_transfers(rows):
    """Plan deterministic transfers from plain rows, preserving each physical total.

    Rows carry kind/id, user_set_id, part_num, color_id, quantity,
    have_quantity and is_spare. Figure and regular inventories share a pool
    only within one copy, exact part number and color. Catalog needs stay intact.
    """
    groups = defaultdict(list)
    for row in rows:
        groups[(row["user_set_id"], row["part_num"], row["color_id"])].append(row)
    changes = []
    transferred = 0
    updated_sets = set()
    for group in groups.values():
        if any((row["have_quantity"] or 0) < 0 or row["quantity"] < 0 for row in group):
            continue
        ordered = sorted(group, key=lambda row: (row["kind"] != "regular", row["id"]))
        sources = [
            row
            for row in ordered
            if row["is_spare"] and (row["have_quantity"] or 0) > 0
        ]
        targets = [
            row
            for row in ordered
            if not row["is_spare"] and (row["have_quantity"] or 0) < row["quantity"]
        ]
        counts = {
            (row["kind"], row["id"]): row["have_quantity"] or 0 for row in ordered
        }
        source_index = 0
        for target in targets:
            target_key = target["kind"], target["id"]
            while counts[target_key] < target["quantity"] and source_index < len(
                sources
            ):
                source = sources[source_index]
                source_key = source["kind"], source["id"]
                amount = min(
                    target["quantity"] - counts[target_key], counts[source_key]
                )
                counts[source_key] -= amount
                counts[target_key] += amount
                transferred += amount
                if amount:
                    updated_sets.add(target["user_set_id"])
                if counts[source_key] == 0:
                    source_index += 1
        for row in ordered:
            count = counts[row["kind"], row["id"]]
            if count != (row["have_quantity"] or 0):
                changes.append({**row, "new_quantity": count})
    return {
        "transferred": transferred,
        "updated_sets": len(updated_sets),
        "updated_rows": len(changes),
        "changes": changes,
    }


def apply_transfers(changes):
    """Guard every old value; a stale plan aborts the caller's whole transaction."""
    for row in changes:
        model = PART_MODELS[row["kind"]]
        result = db.session.execute(
            update(model)
            .where(
                model.id == row["id"],
                model.user_set_id == row["user_set_id"],
                model.part_num == row["part_num"],
                model.color_id == row["color_id"],
                model.quantity == row["quantity"],
                model.is_spare == row["is_spare"],
                model.have_quantity == row["have_quantity"],
                model.user_set_id.in_(
                    select(User_Set.id).where(User_Set.status != "sealed")
                ),
            )
            .values(have_quantity=row["new_quantity"]),
            execution_options={"synchronize_session": False},
        )
        if not isinstance(result, CursorResult) or result.rowcount != 1:
            raise StaleDataError("Inventory changed while reconciling counted spares")
    db.session.expire_all()


def reconcile_spares(copy_ids):
    """Reconcile a materialized selection across both inventories; caller commits."""
    identifiers = set(copy_ids)
    rows = []
    for kind, model in PART_MODELS.items():
        records = db.session.execute(
            select(
                model.id,
                model.user_set_id,
                model.part_num,
                model.color_id,
                model.quantity,
                model.have_quantity,
                model.is_spare,
            )
            .join(User_Set, User_Set.id == model.user_set_id)
            .where(
                model.user_set_id.in_(identifiers),
                User_Set.status != "sealed",
                or_(
                    model.is_spare.is_(True) & (model.have_quantity > 0),
                    model.is_spare.is_(False)
                    & (model.quantity > func.coalesce(model.have_quantity, 0)),
                ),
            )
        ).mappings()
        rows.extend({**row, "kind": kind} for row in records)
    result = plan_transfers(rows)
    apply_transfers(result["changes"])
    return result
