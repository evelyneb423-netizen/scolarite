"""Tâche automatique : export hebdomadaire des étudiants en retard de paiement.

Codes de retour : 0 succès, 1 erreur applicative, 2 options invalides.
Exemple (cron, chaque lundi à 7 h) :
    0 7 * * 1  cd /chemin/du/projet && uv run scolarite-retards
"""

from __future__ import annotations

import argparse
import logging
import os
from collections.abc import Sequence
from datetime import date
from pathlib import Path

from scolarite.exceptions import ScolariteError
from scolarite.exports import exporter_retards_csv
from scolarite.registre import Registre
from scolarite.fabrique import creer_stockage
from scolarite.stockage import Stockage

LOGGER = logging.getLogger("scolarite.retards")
CODE_SUCCES = 0
CODE_ERREUR = 1
CODE_OPTIONS = 2


def _date_iso(texte: str) -> date:
    """Convertit AAAA-MM-JJ pour argparse."""
    try:
        return date.fromisoformat(texte)
    except ValueError:
        raise argparse.ArgumentTypeError(f"date invalide : {texte!r}") from None


def construire_parseur() -> argparse.ArgumentParser:
    """Construit l'analyseur d'options de la tâche."""
    parseur = argparse.ArgumentParser(
        prog="scolarite-retards",
        description="Exporte en CSV les étudiants en retard de paiement.",
    )
    parseur.add_argument(
        "--db",
        default=os.environ.get("SCOLARITE_DB", "scolarite.db"),
        help="chemin de la base SQLite (défaut : $SCOLARITE_DB ou scolarite.db)",
    )
    parseur.add_argument(
        "--stockage",
        choices=["sqlite", "postgres"],
        default=None,
        help="type de stockage (défaut : $SCOLARITE_STOCKAGE ou sqlite)",
    )
    parseur.add_argument(
        "--sortie", default="sorties/retards.csv", help="fichier CSV à produire"
    )
    parseur.add_argument(
        "--date", type=_date_iso, default=None, help="date de référence (AAAA-MM-JJ)"
    )
    parseur.add_argument(
        "--journal", default="scolarite.log", help="fichier de journal"
    )
    parseur.add_argument(
        "-v", "--verbeux", action="store_true", help="journal détaillé (DEBUG)"
    )
    return parseur


def main(argv: Sequence[str] | None = None) -> int:
    """Point d'entrée : retourne le code de retour du processus."""
    try:
        options = construire_parseur().parse_args(argv)
    except SystemExit as sortie:
        return int(sortie.code) if isinstance(sortie.code, int) else CODE_OPTIONS

    logging.basicConfig(
        filename=options.journal,
        encoding="utf-8",
        level=logging.DEBUG if options.verbeux else logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        force=True,
    )
    reference = options.date
    stockage: Stockage | None = None
    try:
        stockage = creer_stockage(options.stockage, options.db)
        registre = Registre(
            stockage, (lambda: reference) if reference else date.today
        )
        LOGGER.info("Début de la tâche (base : %s)", options.db)
        retards = registre.retards()
        chemin = exporter_retards_csv(retards, options.sortie)
        LOGGER.info("%d étudiant(s) en retard exporté(s) vers %s", len(retards), chemin)
        print(f"{len(retards)} étudiant(s) en retard -> {Path(chemin)}")
        return CODE_SUCCES
    except ScolariteError as erreur:
        LOGGER.error("Échec : %s", erreur)
        print(f"Erreur : {erreur}")
        return CODE_ERREUR
    finally:
        if stockage is not None:
            stockage.fermer()
