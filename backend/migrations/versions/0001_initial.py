

from __future__ import annotations

from typing import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

def upgrade() -> None:

    from app.db.base import Base
    from app import models

    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)

    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_table_assets_name_trgm ON table_assets USING gin (name gin_trgm_ops)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_column_assets_name_trgm ON column_assets USING gin (name gin_trgm_ops)"
    )

def downgrade() -> None:
    from app.db.base import Base
    from app import models

    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
