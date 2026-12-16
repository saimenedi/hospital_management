"""link appointments to doctors

Revision ID: 025062e29c4a
Revises: 645ff77227fc
Create Date: 2026-12-16 20:32:59.421702

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '025062e29c4a'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Add the new column, empty for now
    op.add_column("appointments", sa.Column("doctor_id", sa.Integer(), nullable=True))

    # 2. Create any doctor who appears in appointments but not in doctors
    op.execute("""
        INSERT INTO doctors (name, specialization)
        SELECT MIN(trim(a.doctor)), 'Unknown'
        FROM appointments a
        WHERE NOT EXISTS (
            SELECT 1 FROM doctors d
            WHERE lower(trim(d.name)) = lower(trim(a.doctor))
        )
        GROUP BY lower(trim(a.doctor))
    """)

    # 3. Match each appointment to a doctor, ignoring case
    op.execute("""
        UPDATE appointments a
        SET doctor_id = (
            SELECT MIN(d.id) FROM doctors d
            WHERE lower(trim(d.name)) = lower(trim(a.doctor))
        )
    """)

    # 4. Now we can require it, link it and drop the old column
    op.alter_column("appointments", "doctor_id", nullable=False)
    op.create_foreign_key(
        "appointments_doctor_id_fkey", "appointments", "doctors", ["doctor_id"], ["id"]
    )
    op.drop_column("appointments", "doctor")


def downgrade() -> None:
    raise NotImplementedError("Restore from before.dump instead")
