"""Statistiques (pandas) et graphiques (Matplotlib)."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from scolarite.exceptions import DonneeInvalideError, ExportationError
from scolarite.registre import Registre

COLONNES_INSCRIPTIONS = [
    "inscription_id",
    "matricule",
    "code_filiere",
    "annee",
    "du",
    "percu",
    "restant",
    "statut",
    "en_retard",
]


def inscriptions_dataframe(
    registre: Registre, annee: str | None = None
) -> pd.DataFrame:
    """Une ligne par inscription : dû, perçu, restant, statut, retard."""
    lignes = [
        {
            "inscription_id": s.inscription.id,
            "matricule": s.etudiant.matricule,
            "code_filiere": s.filiere.code,
            "annee": s.inscription.annee,
            "du": s.inscription.frais_dus,
            "percu": s.total_verse,
            "restant": s.reste,
            "statut": s.statut.value,
            "en_retard": s.montant_en_retard,
        }
        for s in registre.situations(annee)
    ]
    return pd.DataFrame(lignes, columns=COLONNES_INSCRIPTIONS)


def bilan_par_filiere(inscriptions: pd.DataFrame) -> pd.DataFrame:
    """Montant dû, perçu, restant et taux de recouvrement (%) par filière."""
    colonnes = ["code_filiere", "du", "percu", "restant", "taux_recouvrement"]
    if inscriptions.empty:
        return pd.DataFrame(columns=colonnes)
    bilan = inscriptions.groupby("code_filiere", as_index=False)[
        ["du", "percu", "restant"]
    ].sum()
    bilan["taux_recouvrement"] = (bilan["percu"] / bilan["du"] * 100).round(1)
    return bilan[colonnes]


def taux_recouvrement_global(inscriptions: pd.DataFrame) -> float:
    """Taux de recouvrement (%) sur l'ensemble des inscriptions."""
    du = float(inscriptions["du"].sum())
    if du == 0:
        return 0.0
    return round(float(inscriptions["percu"].sum()) / du * 100, 1)


def versements_dataframe(registre: Registre) -> pd.DataFrame:
    """Une ligne par versement, avec la filière concernée."""
    filieres: dict[int, str] = {}
    lignes = []
    for v in registre.lister_versements():
        if v.inscription_id not in filieres:
            filieres[v.inscription_id] = registre.obtenir_inscription(
                v.inscription_id
            ).code_filiere
        lignes.append(
            {
                "numero_recu": v.numero_recu,
                "date": pd.Timestamp(v.date_versement),
                "montant": v.montant,
                "code_filiere": filieres[v.inscription_id],
            }
        )
    return pd.DataFrame(
        lignes, columns=["numero_recu", "date", "montant", "code_filiere"]
    )


def versements_cumules_par_mois(versements: pd.DataFrame) -> pd.Series:
    """Cumul des versements, mois après mois (index « AAAA-MM »)."""
    if versements.empty:
        return pd.Series(dtype="int64", name="cumul")
    mois = versements["date"].dt.strftime("%Y-%m")
    serie = versements.groupby(mois)["montant"].sum().cumsum()
    serie.name = "cumul"
    return serie


def tracer_versements_cumules(serie: pd.Series, chemin: str | Path) -> Path:
    """Enregistre le graphique des versements cumulés par mois."""
    if serie.empty:
        raise DonneeInvalideError("Aucun versement : graphique impossible.")
    cible = Path(chemin)
    try:
        cible.parent.mkdir(parents=True, exist_ok=True)
        plt.switch_backend("Agg")
        figure, axe = plt.subplots(figsize=(8, 4.5))
        axe.plot(list(serie.index), list(serie.values), marker="o")
        axe.set_title("Versements cumulés par mois")
        axe.set_xlabel("Mois")
        axe.set_ylabel("Total cumulé (FCFA)")
        axe.grid(True, alpha=0.3)
        figure.tight_layout()
        figure.savefig(cible, dpi=120)
        plt.close(figure)
    except OSError as erreur:
        raise ExportationError(f"Écriture impossible : {erreur}") from erreur
    return cible


def tracer_recouvrement(bilan: pd.DataFrame, chemin: str | Path) -> Path:
    """Enregistre le graphique du taux de recouvrement par filière."""
    if bilan.empty:
        raise DonneeInvalideError("Aucune inscription : graphique impossible.")
    cible = Path(chemin)
    try:
        cible.parent.mkdir(parents=True, exist_ok=True)
        plt.switch_backend("Agg")
        figure, axe = plt.subplots(figsize=(8, 4.5))
        axe.bar(list(bilan["code_filiere"]), list(bilan["taux_recouvrement"]))
        axe.set_ylim(0, 100)
        axe.set_title("Taux de recouvrement par filière")
        axe.set_ylabel("%")
        figure.tight_layout()
        figure.savefig(cible, dpi=120)
        plt.close(figure)
    except OSError as erreur:
        raise ExportationError(f"Écriture impossible : {erreur}") from erreur
    return cible
