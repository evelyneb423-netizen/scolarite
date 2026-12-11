"""Stockage : contrat abstrait et implémentation SQLite.

Toutes les requêtes sont paramétrées. Les contraintes (clés primaires, clés
étrangères, CHECK) sont déclarées dans le schéma.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from scolarite.domaine import Etudiant, Filiere, Inscription, Versement


class Stockage(ABC):
    """Contrat que tout stockage de l'application doit respecter."""

    @abstractmethod
    def ajouter_filiere(self, filiere: Filiere) -> None:
        """Enregistre une filière (DoublonError si le code existe)."""

    @abstractmethod
    def modifier_filiere(self, filiere: Filiere) -> None:
        """Met à jour nom et frais d'une filière existante."""

    @abstractmethod
    def obtenir_filiere(self, code: str) -> Filiere:
        """Retourne la filière (IntrouvableError sinon)."""

    @abstractmethod
    def lister_filieres(self) -> list[Filiere]:
        """Liste les filières par code."""

    @abstractmethod
    def ajouter_etudiant(self, etudiant: Etudiant) -> None:
        """Enregistre un étudiant (DoublonError si le matricule existe)."""

    @abstractmethod
    def modifier_etudiant(self, etudiant: Etudiant) -> None:
        """Met à jour nom et prénom d'un étudiant existant."""

    @abstractmethod
    def obtenir_etudiant(self, matricule: str) -> Etudiant:
        """Retourne l'étudiant (IntrouvableError sinon)."""

    @abstractmethod
    def rechercher_etudiants(self, terme: str) -> list[Etudiant]:
        """Recherche par fragment de matricule, nom ou prénom."""

    @abstractmethod
    def ajouter_inscription(self, inscription: Inscription) -> Inscription:
        """Enregistre l'inscription et son échéancier ; retourne la copie avec id."""

    @abstractmethod
    def remplacer_inscription(self, inscription: Inscription) -> None:
        """Remplace réduction et échéancier d'une inscription existante."""

    @abstractmethod
    def obtenir_inscription(self, inscription_id: int) -> Inscription:
        """Retourne l'inscription (IntrouvableError sinon)."""

    @abstractmethod
    def trouver_inscription(self, matricule: str, annee: str) -> Inscription | None:
        """Retourne l'inscription d'un étudiant pour une année, ou None."""

    @abstractmethod
    def lister_inscriptions(self, annee: str | None = None) -> list[Inscription]:
        """Liste les inscriptions, éventuellement d'une seule année."""

    @abstractmethod
    def ajouter_versement(self, versement: Versement) -> Versement:
        """Enregistre un versement ; retourne la copie avec id."""

    @abstractmethod
    def obtenir_versement(self, numero_recu: str) -> Versement:
        """Retourne le versement portant ce numéro de reçu."""

    @abstractmethod
    def lister_versements(self, inscription_id: int | None = None) -> list[Versement]:
        """Liste les versements, éventuellement d'une seule inscription."""

    @abstractmethod
    def total_verse(self, inscription_id: int) -> int:
        """Somme des versements d'une inscription."""

    @abstractmethod
    def prochain_numero_versement(self) -> int:
        """Rang du prochain versement (sert à numéroter les reçus)."""

    @abstractmethod
    def fermer(self) -> None:
        """Libère les ressources du stockage."""
