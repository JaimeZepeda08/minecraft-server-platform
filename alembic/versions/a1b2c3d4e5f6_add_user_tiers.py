"""insert default user tiers free and pro

Revision ID: a1b2c3d4e5f6
Revises: 159f44e5a085
Create Date: 2025-10-02 19:05:00.000000
"""

from alembic import op


# revision identifiers, used by Alembic.
revision = "a1b2c3d4e5f6"
down_revision = "159f44e5a085"
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        """
        INSERT INTO user_tiers (tier_name, max_servers, max_players_per_server, max_ram, price_per_month)
        VALUES 
            ('free', 1, 3, '1G', 0),
            ('pro', 5, 20, '8G', 1000)
        ON CONFLICT (tier_name) DO NOTHING
        """
    )


def downgrade():
    op.execute(
        """
        DELETE FROM user_tiers
        WHERE tier_name IN ('free', 'pro')
        """
    )
