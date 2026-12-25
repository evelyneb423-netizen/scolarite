"""Choix du stockage selon la configuration (variables d'environnement).

- ``SCOLARITE_STOCKAGE`` : ``sqlite`` (défaut) ou ``postgres``.
- ``SCOLARITE_DB`` : chemin de la base SQLite (défaut ``scolarite.db``).
- ``SCOLARITE_PG_DSN`` : chaîne de connexion PostgreSQL.
  Ne jamais écrire ce mot de passe dans le dépôt.
"""

from __future__ import annotations

import os
from typing import cast

from scolarite.exceptions import DonneeInvalideError, StockageError
from scolarite.stockage import SqliteStockage, Stockage


def creer_stockage(
    type_stockage: str | None = None, chemin_sqlite: str | None = None
) -> Stockage:
    """Retourne le stockage demandé (arguments, sinon variables d'environnement)."""
    choix = (type_stockage or os.environ.get("SCOLARITE_STOCKAGE", "sqlite")).lower()

    if choix == "sqlite":
        return SqliteStockage(
            chemin_sqlite or os.environ.get("SCOLARITE_DB", "scolarite.db")
        )

    if choix in ("postgres", "postgresql"):
        dsn = os.environ.get("SCOLARITE_PG_DSN", "")

        if not dsn:
            raise DonneeInvalideError(
                "Variable SCOLARITE_PG_DSN manquante pour le stockage PostgreSQL."
            )

        try:
            from scolarite.stockage_postgres import PostgresStockage  # type: ignore[import-untyped]
        except ImportError as erreur:
            raise StockageError(
                "PostgreSQL indisponible : lancez « uv sync --extra postgres »."
            ) from erreur

        return cast(Stockage, PostgresStockage(dsn))

    raise DonneeInvalideError(
        f"Type de stockage inconnu : {choix!r} (attendu : sqlite ou postgres)."
    )
