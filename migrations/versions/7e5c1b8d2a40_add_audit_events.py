"""Add audit events for account and student activity.

Revision ID: 7e5c1b8d2a40
Revises: 498b0f8cc24d
Create Date: 2026-10-22 19:55:00.000000
"""
from alembic import op
import sqlalchemy as sa


revision = '7e5c1b8d2a40'
down_revision = '498b0f8cc24d'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'audit_events',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('event_type', sa.String(length=40), nullable=False),
        sa.Column('actor_username', sa.String(length=100), nullable=False),
        sa.Column('actor_role', sa.String(length=20), nullable=False),
        sa.Column('target', sa.String(length=100), nullable=True),
        sa.Column('details', sa.String(length=250), nullable=True),
        sa.Column('success', sa.Boolean(), nullable=True),
        sa.Column('timestamp', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_audit_events_event_type', 'audit_events', ['event_type'])
    op.create_index('ix_audit_events_timestamp', 'audit_events', ['timestamp'])


def downgrade():
    op.drop_index('ix_audit_events_timestamp', table_name='audit_events')
    op.drop_index('ix_audit_events_event_type', table_name='audit_events')
    op.drop_table('audit_events')
