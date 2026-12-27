"""Tabela `uid_replaced`: uid, który przestał oznaczać przepis, i uid, który go zastąpił.

Węzeł (`act_nodes`) jest tożsamością przepisu przez wszystkie wersje aktu, a jego `uid` liczy się
z pierwszego tekstu, w którym przepis się pojawił. Dopóki teksty jednolite nie były dopasowywane do
poprzedników, ten sam przepis dostawał w każdym z nich osobny węzeł, więc odbiorca danych mógł
zapamiętać uid, który po naprawie łańcucha tożsamości nie stoi już przy żadnej jednostce.
Naprawa nie kasuje węzłów (wiersze zostają), ale zostawia stary uid bez jednostek; ta tabela mówi,
który uid go zastąpił, żeby `/api/przepisy` dalej odpowiadało na stary uid i podawało obecny.

Wiersz powstaje tylko dla uid, którego nie ma już na żadnej jednostce; gdy uid wraca, wiersz znika.
Dopisanie tabeli niczego nie niszczy, więc rewizja nie ma odwrotności.
"""

from alembic import op

revision = "c0016"
down_revision = "c0015"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE IF NOT EXISTS uid_replaced (
            old_uid TEXT PRIMARY KEY,
            new_uid TEXT NOT NULL,
            act_id BIGINT,
            replaced_at TEXT NOT NULL
        )""")
    op.execute("CREATE INDEX IF NOT EXISTS idx_uid_replaced_new ON uid_replaced (new_uid)")


def downgrade() -> None:
    raise NotImplementedError(
        "Rewizja c0016 nie ma odwrotności: wracasz do kopii (`kopia --przywroc`).")
