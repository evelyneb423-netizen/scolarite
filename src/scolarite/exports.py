"""Exportations : bilan (CSV), reçu (JSON), liste des retards (CSV)."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pandas as pd

from scolarite.exceptions import ExportationError
from scolarite.registre import Registre, Retard


def _preparer(chemin: str | Path) -> Path:
    """Crée le dossier parent si besoin ; erreur métier si impossible."""
    cible = Path(chemin)
    try:
        cible.parent.mkdir(parents=True, exist_ok=True)
    except OSError as erreur:
        raise ExportationError(f"Dossier inaccessible : {erreur}") from erreur
    return cible


def exporter_bilan_csv(bilan: pd.DataFrame, chemin: str | Path) -> Path:
    """Écrit le bilan par filière dans un CSV."""
    cible = _preparer(chemin)
    try:
        bilan.to_csv(cible, index=False, encoding="utf-8")
    except OSError as erreur:
        raise ExportationError(f"Écriture impossible : {erreur}") from erreur
    return cible


def exporter_retards_csv(retards: list[Retard], chemin: str | Path) -> Path:
    """Écrit la liste des étudiants en retard dans un CSV."""
    cible = _preparer(chemin)
    try:
        with open(cible, "w", newline="", encoding="utf-8") as fichier:
            ecrivain = csv.writer(fichier)
            ecrivain.writerow(
                [
                    "matricule",
                    "nom",
                    "prenom",
                    "filiere",
                    "annee",
                    "montant_en_retard",
                    "plus_ancienne_echeance",
                ]
            )
            for r in retards:
                ecrivain.writerow(
                    [
                        r.matricule,
                        r.nom,
                        r.prenom,
                        r.code_filiere,
                        r.annee,
                        r.montant_en_retard,
                        r.echeance_la_plus_ancienne.isoformat(),
                    ]
                )
    except OSError as erreur:
        raise ExportationError(f"Écriture impossible : {erreur}") from erreur
    return cible


def exporter_recu_json(
    registre: Registre, numero_recu: str, chemin: str | Path
) -> Path:
    """Écrit un reçu de versement au format JSON."""
    versement = registre.obtenir_versement(numero_recu)
    situation = registre.situation(versement.inscription_id)
    contenu = {
        "numero_recu": versement.numero_recu,
        "date": versement.date_versement.isoformat(),
        "montant": versement.montant,
        "etudiant": {
            "matricule": situation.etudiant.matricule,
            "nom": situation.etudiant.nom,
            "prenom": situation.etudiant.prenom,
        },
        "filiere": situation.filiere.code,
        "annee": situation.inscription.annee,
        "frais_dus": situation.inscription.frais_dus,
        "total_verse": situation.total_verse,
        "reste": situation.reste,
        "statut": situation.statut.value,
    }
    cible = _preparer(chemin)
    try:
        cible.write_text(
            json.dumps(contenu, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    except OSError as erreur:
        raise ExportationError(f"Écriture impossible : {erreur}") from erreur
    return cible
