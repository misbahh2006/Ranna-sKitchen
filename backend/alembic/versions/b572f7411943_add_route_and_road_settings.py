"""add route and road settings

Revision ID: b572f7411943
Revises: 
Create Date: 2026-08-12 17:27:11.165496

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import text

# revision identifiers, used by Alembic.
revision: str = 'b572f7411943'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _fk_exists(table: str, fk: str) -> bool:
    bind = op.get_bind()
    return bind.execute(
        text(
            "SELECT COUNT(*) FROM information_schema.TABLE_CONSTRAINTS "
            "WHERE CONSTRAINT_SCHEMA = DATABASE() AND TABLE_NAME = :t "
            "AND CONSTRAINT_NAME = :fk AND CONSTRAINT_TYPE = 'FOREIGN KEY'"
        ),
        {"t": table, "fk": fk},
    ).scalar() > 0


def _index_exists(table: str, index: str) -> bool:
    bind = op.get_bind()
    return bind.execute(
        text(
            "SELECT COUNT(*) FROM information_schema.STATISTICS "
            "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = :t AND INDEX_NAME = :i"
        ),
        {"t": table, "i": index},
    ).scalar() > 0


def _column_exists(table: str, column: str) -> bool:
    bind = op.get_bind()
    return bind.execute(
        text(
            "SELECT COUNT(*) FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = :t AND COLUMN_NAME = :c"
        ),
        {"t": table, "c": column},
    ).scalar() > 0


def upgrade() -> None:
    # Drop legacy foreign keys (idempotent) so we can drop 'area' and rename routes.route_id.
    for table, fk in [
        ("roads", "roads_ibfk_1"),
        ("route_areas", "route_areas_ibfk_1"),
        ("route_areas", "route_areas_ibfk_2"),
    ]:
        if _fk_exists(table, fk):
            op.drop_constraint(fk, table, type_='foreignkey')

    # Legacy 'area' table no longer exists in the models - remove it.
    op.execute("DROP TABLE IF EXISTS area")

    # routes: route_id -> id to match Routes.id (keep NOT NULL AUTO_INCREMENT).
    if not _column_exists("routes", "id"):
        op.execute("ALTER TABLE routes CHANGE route_id id INTEGER NOT NULL AUTO_INCREMENT")

    if _index_exists("routes", "ix_routes_route_id"):
        op.drop_index("ix_routes_route_id", table_name="routes")
    if not _index_exists("routes", "ix_routes_id"):
        op.create_index(op.f("ix_routes_id"), "routes", ["id"], unique=False)

    # Recreate foreign keys pointing to the new schema.
    op.create_foreign_key("fk_roads_route_id", "roads", "routes", ["route_id"], ["id"])
    op.create_foreign_key("fk_route_areas_area_id", "route_areas", "delivery_areas", ["area_id"], ["id"])
    op.create_foreign_key("fk_route_areas_route_id", "route_areas", "routes", ["route_id"], ["id"])


def downgrade() -> None:
    op.drop_constraint('fk_route_areas_route_id', 'route_areas', type_='foreignkey')
    op.drop_constraint('fk_route_areas_area_id', 'route_areas', type_='foreignkey')
    op.drop_constraint('fk_roads_route_id', 'roads', type_='foreignkey')

    op.alter_column('routes', 'id', new_column_name='route_id', existing_type=sa.Integer())
    op.drop_index(op.f('ix_routes_id'), table_name='routes')
    op.create_index('ix_routes_route_id', 'routes', ['route_id'], unique=False)

    op.create_foreign_key('roads_ibfk_1', 'roads', 'routes', ['route_id'], ['route_id'])
    op.create_foreign_key('route_areas_ibfk_2', 'route_areas', 'routes', ['route_id'], ['route_id'])
    op.create_foreign_key('route_areas_ibfk_1', 'route_areas', 'area', ['area_id'], ['area_id'])