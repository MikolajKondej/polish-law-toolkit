"""Ręcznie ustawione dziedziny prawa aktu: tabela `unified_act_fields`.

Automatyczny podział (`legal_domain`) zgaduje z tytułu i słów kluczowych, więc czasem się
myli. Wiersz tej tabeli to wybór człowieka i wygrywa z zgadywaniem; brak wiersza znaczy
„zgaduj”. Klucz to adres ELI, nie `act_id`, tak samo jak przy ulubionych: wybór może
dotyczyć aktu, którego jeszcze nie pobrano, i przeżywa ponowny import. `fields` to lista
JSON kluczy dziedzin; pusta lista znaczy „żadna”, i to też jest wybór.
"""

from alembic import op

revision = "u0005"
down_revision = "u0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """CREATE TABLE IF NOT EXISTS unified_act_fields (
            eli     TEXT PRIMARY KEY,
            fields  TEXT NOT NULL,
            set_at  TEXT NOT NULL
        )""")


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS unified_act_fields")
