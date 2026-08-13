"""sync order model otp columns

Revision ID: 2aacf90921e9
Revises: ed7420527c8c
Create Date: 2026-08-13 23:17:37.662674

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '2aacf90921e9'
down_revision: Union[str, None] = 'ed7420527c8c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # --- rider_cash_entries (model exists, table missing) ---
    op.create_table(
        'rider_cash_entries',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('rider_id', sa.Integer(), nullable=False),
        sa.Column('order_id', sa.Integer(), nullable=False),
        sa.Column('amount', sa.Float(), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.Column('collected_at', sa.DateTime(), nullable=True),
        sa.Column('settled_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['order_id'], ['orders.id']),
        sa.ForeignKeyConstraint(['rider_id'], ['riders.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_rider_cash_entries_id'), 'rider_cash_entries', ['id'], unique=False)
    op.create_index(op.f('ix_rider_cash_entries_order_id'), 'rider_cash_entries', ['order_id'], unique=True)
    op.create_index(op.f('ix_rider_cash_entries_rider_id'), 'rider_cash_entries', ['rider_id'], unique=False)

    # --- orders: OTP columns ---
    op.add_column('orders', sa.Column('delivery_otp', sa.String(length=255), nullable=True))
    op.add_column('orders', sa.Column('delivery_otp_generated_by', sa.Integer(), nullable=True))
    op.add_column('orders', sa.Column('delivery_otp_generated_at', sa.DateTime(), nullable=True))
    op.add_column('orders', sa.Column('delivery_otp_expiry', sa.DateTime(), nullable=True))
    op.add_column('orders', sa.Column('delivery_otp_attempts', sa.Integer(), nullable=True))
    op.add_column('orders', sa.Column('delivery_otp_used_at', sa.DateTime(), nullable=True))
    op.execute("UPDATE orders SET delivery_otp_attempts = 0 WHERE delivery_otp_attempts IS NULL")
    op.alter_column('orders', 'delivery_otp_attempts', existing_type=sa.Integer(), nullable=False)
    op.create_index(op.f('ix_orders_delivery_otp_generated_by'), 'orders', ['delivery_otp_generated_by'], unique=False)
    op.create_foreign_key(None, 'orders', 'riders', ['delivery_otp_generated_by'], ['id'])

    # --- riders: name/phone/created_at (existing rows need backfill) ---
    op.add_column('riders', sa.Column('name', sa.String(length=100), nullable=True))
    op.add_column('riders', sa.Column('phone', sa.String(length=15), nullable=True))
    op.add_column('riders', sa.Column('created_at', sa.DateTime(), nullable=True))
    op.execute(
        "UPDATE riders r "
        "LEFT JOIN user u ON u.id = r.user_id "
        "SET r.name = COALESCE(u.name, CONCAT('rider_', r.id), '') "
    )
    op.execute("UPDATE riders SET phone = CONCAT('9', LPAD(id, 9, '0')) WHERE phone IS NULL OR phone = ''")
    op.alter_column('riders', 'name', existing_type=sa.String(length=100), nullable=False)
    op.alter_column('riders', 'phone', existing_type=sa.String(length=15), nullable=False)
    op.create_index(op.f('ix_riders_phone'), 'riders', ['phone'], unique=True)


def downgrade() -> None:
    op.drop_index(op.f('ix_riders_phone'), table_name='riders')
    op.drop_column('riders', 'created_at')
    op.drop_column('riders', 'phone')
    op.drop_column('riders', 'name')
    op.drop_constraint(None, 'orders', type_='foreignkey')
    op.drop_index(op.f('ix_orders_delivery_otp_generated_by'), table_name='orders')
    op.drop_column('orders', 'delivery_otp_used_at')
    op.drop_column('orders', 'delivery_otp_attempts')
    op.drop_column('orders', 'delivery_otp_expiry')
    op.drop_column('orders', 'delivery_otp_generated_at')
    op.drop_column('orders', 'delivery_otp_generated_by')
    op.drop_column('orders', 'delivery_otp')
    op.drop_index(op.f('ix_rider_cash_entries_rider_id'), table_name='rider_cash_entries')
    op.drop_index(op.f('ix_rider_cash_entries_order_id'), table_name='rider_cash_entries')
    op.drop_index(op.f('ix_rider_cash_entries_id'), table_name='rider_cash_entries')
    op.drop_table('rider_cash_entries')
