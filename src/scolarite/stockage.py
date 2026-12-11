"""Stockage : contrat abstrait et implémentation SQLite.

Toutes les requêtes sont paramétrées. Les contraintes (clés primaires, clés
étrangères, CHECK) sont déclarées dans le schéma.
"""

from __future__ import annotations

import sqlite3
from abc import ABC, abstractmethod
from pathlib import Path

from scolarite.domaine import Etudiant, Filiere, Inscription, Versement
from scolarite.exceptions import (
    DonneeInvalideError,
    DoublonError,
    IntrouvableError,
    StockageError,
)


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


_SCHEMA = """
CREATE TABLE IF NOT EXISTS filiere (
    code TEXT PRIMARY KEY,
    nom TEXT NOT NULL CHECK (length(nom) > 0),
    frais INTEGER NOT NULL CHECK (frais > 0)
);
CREATE TABLE IF NOT EXISTS etudiant (
    matricule TEXT PRIMARY KEY,
    nom TEXT NOT NULL CHECK (length(nom) > 0),
    prenom TEXT NOT NULL CHECK (length(prenom) > 0)
);
CREATE TABLE IF NOT EXISTS inscription (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    matricule TEXT NOT NULL REFERENCES etudiant (matricule),
    code_filiere TEXT NOT NULL REFERENCES filiere (code),
    annee TEXT NOT NULL CHECK (annee GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9][0-9][0-9]'),
    frais_filiere INTEGER NOT NULL CHECK (frais_filiere > 0),
    reduction_pct INTEGER NOT NULL DEFAULT 0 CHECK (reduction_pct BETWEEN 0 AND 90),
    motif_reduction TEXT NOT NULL DEFAULT '',
    UNIQUE (matricule, annee)
);
CREATE TABLE IF NOT EXISTS echeance (
    inscription_id INTEGER NOT NULL REFERENCES inscription (id) ON DELETE CASCADE,
    numero INTEGER NOT NULL CHECK (numero >= 1),
    date_limite TEXT NOT NULL,
    montant INTEGER NOT NULL CHECK (montant > 0),
    PRIMARY KEY (inscription_id, numero)
);
CREATE TABLE IF NOT EXISTS versement (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    inscription_id INTEGER NOT NULL REFERENCES inscription (id),
    montant INTEGER NOT NULL CHECK (montant > 0),
    date_versement TEXT NOT NULL,
    numero_recu TEXT NOT NULL UNIQUE
);
"""


def _traduire(erreur: sqlite3.IntegrityError) -> Exception:
    """Convertit une violation de contrainte SQLite en exception métier."""
    message = str(erreur)
    if "FOREIGN KEY" in message:
        return IntrouvableError("Référence inconnue (étudiant, filière ou inscription).")
    if "UNIQUE" in message or "PRIMARY KEY" in message:
        return DoublonError("Cet enregistrement existe déjà.")
    return DonneeInvalideError(f"Contrainte de la base violée : {message}")


class SqliteStockage(Stockage):
    """Stockage dans une base SQLite (fichier ou mémoire)."""

    def __init__(self, chemin: str | Path = ":memory:") -> None:
        try:
            self._conn = sqlite3.connect(str(chemin))
            self._conn.row_factory = sqlite3.Row
            self._conn.execute("PRAGMA foreign_keys = ON")
            self._conn.executescript(_SCHEMA)
        except sqlite3.Error as erreur:
            raise StockageError(f"Impossible d'ouvrir la base : {erreur}") from erreur

    def _ecrire(self, requete: str, params: tuple[object, ...] = ()) -> sqlite3.Cursor:
        """Exécute une écriture dans une transaction."""
        try:
            with self._conn:
                return self._conn.execute(requete, params)
        except sqlite3.IntegrityError as erreur:
            raise _traduire(erreur) from erreur
        except sqlite3.Error as erreur:
            raise StockageError(str(erreur)) from erreur

    def _lire(self, requete: str, params: tuple[object, ...] = ()) -> list[sqlite3.Row]:
        """Exécute une lecture et retourne toutes les lignes."""
        try:
            return self._conn.execute(requete, params).fetchall()
        except sqlite3.Error as erreur:
            raise StockageError(str(erreur)) from erreur

    # --- filières -------------------------------------------------------
    def ajouter_filiere(self, filiere: Filiere) -> None:
        self._ecrire(
            "INSERT INTO filiere (code, nom, frais) VALUES (?, ?, ?)",
            (filiere.code, filiere.nom, filiere.frais),
        )

    def modifier_filiere(self, filiere: Filiere) -> None:
        curseur = self._ecrire(
            "UPDATE filiere SET nom = ?, frais = ? WHERE code = ?",
            (filiere.nom, filiere.frais, filiere.code),
        )
        if curseur.rowcount == 0:
            raise IntrouvableError(f"Filière inconnue : {filiere.code}")

    def obtenir_filiere(self, code: str) -> Filiere:
        lignes = self._lire("SELECT * FROM filiere WHERE code = ?", (code.upper(),))
        if not lignes:
            raise IntrouvableError(f"Filière inconnue : {code}")
        return Filiere(lignes[0]["code"], lignes[0]["nom"], lignes[0]["frais"])

    def lister_filieres(self) -> list[Filiere]:
        lignes = self._lire("SELECT * FROM filiere ORDER BY code")
        return [Filiere(r["code"], r["nom"], r["frais"]) for r in lignes]

    # --- étudiants ------------------------------------------------------
    def ajouter_etudiant(self, etudiant: Etudiant) -> None:
        self._ecrire(
            "INSERT INTO etudiant (matricule, nom, prenom) VALUES (?, ?, ?)",
            (etudiant.matricule, etudiant.nom, etudiant.prenom),
        )

    def modifier_etudiant(self, etudiant: Etudiant) -> None:
        curseur = self._ecrire(
            "UPDATE etudiant SET nom = ?, prenom = ? WHERE matricule = ?",
            (etudiant.nom, etudiant.prenom, etudiant.matricule),
        )
        if curseur.rowcount == 0:
            raise IntrouvableError(f"Étudiant inconnu : {etudiant.matricule}")

    def obtenir_etudiant(self, matricule: str) -> Etudiant:
        lignes = self._lire(
            "SELECT * FROM etudiant WHERE matricule = ?", (matricule.upper(),)
        )
        if not lignes:
            raise IntrouvableError(f"Étudiant inconnu : {matricule}")
        r = lignes[0]
        return Etudiant(r["matricule"], r["nom"], r["prenom"])

    def rechercher_etudiants(self, terme: str) -> list[Etudiant]:
        motif = f"%{terme.strip()}%"
        lignes = self._lire(
            "SELECT * FROM etudiant WHERE matricule LIKE ? OR nom LIKE ? "
            "OR prenom LIKE ? ORDER BY nom, prenom",
            (motif, motif, motif),
        )
        return [Etudiant(r["matricule"], r["nom"], r["prenom"]) for r in lignes]
