"""Importation d'inscriptions depuis un fichier CSV.

Colonnes obligatoires : matricule, nom, prenom, code_filiere, annee.
Colonnes facultatives : tranches, reduction, motif, date_inscription (AAAA-MM-JJ).
Les lignes fautives sont écartées et signalées avec leur numéro de ligne.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from scolarite.exceptions import (
    DonneeInvalideError,
    ImportationError,
    IntrouvableError,
    ScolariteError,
)
from scolarite.registre import Registre

COLONNES_OBLIGATOIRES = ("matricule", "nom", "prenom", "code_filiere", "annee")


@dataclass
class RapportImportation:
    """Résultat d'une importation."""

    importees: int = 0
    erreurs: list[tuple[int, str]] = field(default_factory=list)


def _entier(texte: str, champ: str, defaut: int) -> int:
    """Convertit un champ CSV en entier (défaut si vide)."""
    texte = texte.strip()
    if not texte:
        return defaut
    try:
        return int(texte)
    except ValueError:
        raise DonneeInvalideError(f"« {champ} » doit être un entier : {texte!r}") from None


def _jour(texte: str) -> date | None:
    """Convertit une date AAAA-MM-JJ (None si vide)."""
    texte = texte.strip()
    if not texte:
        return None
    try:
        return date.fromisoformat(texte)
    except ValueError:
        raise DonneeInvalideError(f"Date invalide : {texte!r}") from None


def importer_inscriptions(registre: Registre, chemin: str | Path) -> RapportImportation:
    """Importe les inscriptions d'un CSV ; une ligne fautive n'arrête pas l'import."""
    rapport = RapportImportation()
    try:
        with open(chemin, newline="", encoding="utf-8-sig") as fichier:
            lecteur = csv.DictReader(fichier)
            manquantes = [
                c for c in COLONNES_OBLIGATOIRES if c not in (lecteur.fieldnames or [])
            ]
            if manquantes:
                raise ImportationError(
                    "Colonnes manquantes : " + ", ".join(manquantes)
                )
            for ligne in lecteur:
                numero = lecteur.line_num
                try:
                    _importer_ligne(registre, ligne)
                    rapport.importees += 1
                except ScolariteError as erreur:
                    rapport.erreurs.append((numero, str(erreur)))
    except OSError as erreur:
        raise ImportationError(f"Lecture impossible : {erreur}") from erreur
    return rapport


def _importer_ligne(registre: Registre, ligne: dict[str, str | None]) -> None:
    """Traite une ligne : crée l'étudiant au besoin puis l'inscrit."""

    def champ(nom: str) -> str:
        return (ligne.get(nom) or "").strip()

    code = champ("code_filiere")
    registre.obtenir_filiere(code)
    tranches = _entier(champ("tranches"), "tranches", 3)
    reduction = _entier(champ("reduction"), "reduction", 0)
    debut = _jour(champ("date_inscription"))
    matricule = champ("matricule")
    try:
        registre.obtenir_etudiant(matricule)
    except IntrouvableError:
        registre.creer_etudiant(matricule, champ("nom"), champ("prenom"))
    registre.inscrire(
        matricule,
        code,
        champ("annee"),
        nb_tranches=tranches,
        pourcentage=reduction,
        motif=champ("motif"),
        date_debut=debut,
    )
