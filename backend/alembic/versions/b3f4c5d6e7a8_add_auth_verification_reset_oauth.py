"""Add auth verification, password reset, and OAuth account tables.

Revision ID: b3f4c5d6e7a8
Revises: e2f3a4b5c6d7
Create Date: 2026-12-08
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "b3f4c5d6e7a8"
down_revision: str | Sequence[str] | None = "e2f3a4b5c6d7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add auth verification/reset/OAuth tables and columns."""
    op.add_column(
        "users", sa.Column("email_verified_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column(
        "users", sa.Column("token_version", sa.Integer(), nullable=False, server_default="0")
    )

    op.create_table(
        "auth_email_verification_tokens",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("token_hash", sa.String(length=128), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_auth_email_verification_tokens_user_id", "auth_email_verification_tokens", ["user_id"]
    )
    op.create_index(
        "ix_auth_email_verification_tokens_token_hash",
        "auth_email_verification_tokens",
        ["token_hash"],
        unique=True,
    )

    op.create_table(
        "auth_password_reset_tokens",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("token_hash", sa.String(length=128), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_auth_password_reset_tokens_user_id", "auth_password_reset_tokens", ["user_id"]
    )
    op.create_index(
        "ix_auth_password_reset_tokens_token_hash",
        "auth_password_reset_tokens",
        ["token_hash"],
        unique=True,
    )

    op.create_table(
        "auth_oauth_accounts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("provider", sa.String(length=32), nullable=False),
        sa.Column("provider_subject", sa.String(length=255), nullable=False),
        sa.Column("email", sa.String(length=254), nullable=True),
        sa.Column("email_verified", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("provider", "provider_subject", name="uq_auth_oauth_provider_subject"),
    )
    op.create_index("ix_auth_oauth_accounts_user_id", "auth_oauth_accounts", ["user_id"])


def downgrade() -> None:
    """Drop auth verification/reset/OAuth schema additions."""
    op.drop_index("ix_auth_oauth_accounts_user_id", table_name="auth_oauth_accounts")
    op.drop_table("auth_oauth_accounts")
    op.drop_index(
        "ix_auth_password_reset_tokens_token_hash", table_name="auth_password_reset_tokens"
    )
    op.drop_index("ix_auth_password_reset_tokens_user_id", table_name="auth_password_reset_tokens")
    op.drop_table("auth_password_reset_tokens")
    op.drop_index(
        "ix_auth_email_verification_tokens_token_hash", table_name="auth_email_verification_tokens"
    )
    op.drop_index(
        "ix_auth_email_verification_tokens_user_id", table_name="auth_email_verification_tokens"
    )
    op.drop_table("auth_email_verification_tokens")
    op.drop_column("users", "token_version")
    op.drop_column("users", "email_verified_at")
