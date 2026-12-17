"""Registre : applique les règles de gestion au-dessus du stockage.

Règles appliquées :
1. un étudiant n'a qu'une inscription par année universitaire ;
2. le total des versements ne dépasse jamais les frais dus ;
3. un versement est strictement positif et n'est pas daté du futur ;
4. une inscription est « validée » dès la première tranche réglée et
   « soldée » quand tout est payé ;
5. une réduction exige un motif et ne peut pas passer sous le montant déjà versé.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date

from scolarite.domaine import (
    Etudiant,
    Filiere,
    Inscription,
    Reduction,
    StatutInscription,
    Versement,
    calculer_echeancier,
    valider_annee,
)
from scolarite.exceptions import (
    DonneeInvalideError,
    InscriptionExistanteError,
    SurpaiementError,
)
from scolarite.stockage import Stockage


@dataclass(frozen=True)
class Situation:
    """Photographie financière d'une inscription."""

    inscription: Inscription
    etudiant: Etudiant
    filiere: Filiere
    total_verse: int
    reste: int
    statut: StatutInscription
    montant_en_retard: int


@dataclass(frozen=True)
class Retard:
    """Un étudiant en retard de paiement."""

    matricule: str
    nom: str
    prenom: str
    code_filiere: str
    annee: str
    montant_en_retard: int
    echeance_la_plus_ancienne: date


def annee_universitaire(jour: date) -> str:
    """Année universitaire contenant ``jour`` (elle commence en septembre)."""
    debut = jour.year if jour.month >= 9 else jour.year - 1
    return f"{debut}-{debut + 1}"


class Registre:
    """Service métier : toutes les opérations passent par ici."""

    def __init__(
        self,
        stockage: Stockage,
        aujourdhui: Callable[[], date] = date.today,
    ) -> None:
        self._stockage = stockage
        self._aujourdhui = aujourdhui

    def aujourdhui(self) -> date:
        """Date du jour selon l'horloge du registre."""
        return self._aujourdhui()

    # --- filières -------------------------------------------------------
    def creer_filiere(self, code: str, nom: str, frais: int) -> Filiere:
        """Crée une filière."""
        filiere = Filiere(code, nom, frais)
        self._stockage.ajouter_filiere(filiere)
        return filiere

    def modifier_filiere(
        self, code: str, nom: str | None = None, frais: int | None = None
    ) -> Filiere:
        """Modifie nom et/ou frais. Les inscriptions existantes ne changent pas."""
        filiere = self._stockage.obtenir_filiere(code)
        if nom is not None:
            filiere.nom = nom
        if frais is not None:
            filiere.frais = frais
        self._stockage.modifier_filiere(filiere)
        return filiere

    def obtenir_filiere(self, code: str) -> Filiere:
        """Retourne une filière."""
        return self._stockage.obtenir_filiere(code)

    def lister_filieres(self) -> list[Filiere]:
        """Liste les filières."""
        return self._stockage.lister_filieres()

    # --- étudiants ------------------------------------------------------
    def creer_etudiant(self, matricule: str, nom: str, prenom: str) -> Etudiant:
        """Crée un étudiant."""
        etudiant = Etudiant(matricule, nom, prenom)
        self._stockage.ajouter_etudiant(etudiant)
        return etudiant

    def modifier_etudiant(
        self, matricule: str, nom: str | None = None, prenom: str | None = None
    ) -> Etudiant:
        """Modifie nom et/ou prénom d'un étudiant."""
        etudiant = self._stockage.obtenir_etudiant(matricule)
        if nom is not None:
            etudiant.nom = nom
        if prenom is not None:
            etudiant.prenom = prenom
        self._stockage.modifier_etudiant(etudiant)
        return etudiant

    def obtenir_etudiant(self, matricule: str) -> Etudiant:
        """Retourne un étudiant."""
        return self._stockage.obtenir_etudiant(matricule)

    def rechercher_etudiants(self, terme: str) -> list[Etudiant]:
        """Recherche par fragment de matricule, nom ou prénom."""
        if not terme.strip():
            raise DonneeInvalideError("Le terme de recherche ne peut pas être vide.")
        return self._stockage.rechercher_etudiants(terme)
