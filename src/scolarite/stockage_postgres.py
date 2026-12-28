"""Stockage PostgreSQL : même contrat que SqliteStockage (extension du projet).

Nécessite ``psycopg`` (``uv sync --extra postgres``) et un serveur PostgreSQL.
Toutes les requêtes sont paramétrées (``%s``).
"""

from __future__ import annotations

from datetime import date
from typing import Any

import psycopg
from psycopg.rows import dict_row

from scolarite.domaine import (
    Echeance,
    Etudiant,
    Filiere,
    Inscription,
    Reduction,
    Versement,
)
from scolarite.exceptions import (
    DonneeInvalideError,
    DoublonError,
    IntrouvableError,
    StockageError,
)
from scolarite.stockage import Stockage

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
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    matricule TEXT NOT NULL REFERENCES etudiant (matricule),
    code_filiere TEXT NOT NULL REFERENCES filiere (code),
    annee TEXT NOT NULL CHECK (annee ~ '^[0-9]{4}-[0-9]{4}$'),
    frais_filiere INTEGER NOT NULL CHECK (frais_filiere > 0),
    reduction_pct INTEGER NOT NULL DEFAULT 0 CHECK (reduction_pct BETWEEN 0 AND 90),
    motif_reduction TEXT NOT NULL DEFAULT '',
    UNIQUE (matricule, annee)
);
CREATE TABLE IF NOT EXISTS echeance (
    inscription_id INTEGER NOT NULL REFERENCES inscription (id) ON DELETE CASCADE,
    numero INTEGER NOT NULL CHECK (numero >= 1),
    date_limite DATE NOT NULL,
    montant INTEGER NOT NULL CHECK (montant > 0),
    PRIMARY KEY (inscription_id, numero)
);
CREATE TABLE IF NOT EXISTS versement (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    inscription_id INTEGER NOT NULL REFERENCES inscription (id),
    montant INTEGER NOT NULL CHECK (montant > 0),
    date_versement DATE NOT NULL,
    numero_recu TEXT NOT NULL UNIQUE
);
"""


def _traduire(erreur: psycopg.IntegrityError) -> Exception:
    """Convertit une violation de contrainte PostgreSQL en exception métier."""
    if isinstance(erreur, psycopg.errors.ForeignKeyViolation):
        return IntrouvableError("Référence inconnue (étudiant, filière ou inscription).")
    if isinstance(erreur, psycopg.errors.UniqueViolation):
        return DoublonError("Cet enregistrement existe déjà.")
    return DonneeInvalideError(f"Contrainte de la base violée : {erreur}")


class PostgresStockage(Stockage):
    """Stockage dans une base PostgreSQL (connexion par DSN)."""

    def __init__(self, dsn: str) -> None:
        try:
            self._conn: psycopg.Connection[dict[str, Any]] = psycopg.connect(
                dsn, row_factory=dict_row, autocommit=True
            )
            self._conn.execute(_SCHEMA)
        except psycopg.Error as erreur:
            raise StockageError(f"Connexion PostgreSQL impossible : {erreur}") from erreur

    def _ecrire(self, requete: str, params: tuple[object, ...] = ()) -> int:
        """Exécute une écriture dans une transaction ; retourne rowcount."""
        try:
            with self._conn.transaction():
                return self._conn.execute(requete, params).rowcount
        except psycopg.IntegrityError as erreur:
            raise _traduire(erreur) from erreur
        except psycopg.Error as erreur:
            raise StockageError(str(erreur)) from erreur

    def _lire(self, requete: str, params: tuple[object, ...] = ()) -> list[dict[str, Any]]:
        """Exécute une lecture et retourne toutes les lignes."""
        try:
            return self._conn.execute(requete, params).fetchall()
        except psycopg.Error as erreur:
            raise StockageError(str(erreur)) from erreur

    # --- filières -------------------------------------------------------
    def ajouter_filiere(self, filiere: Filiere) -> None:
        self._ecrire(
            "INSERT INTO filiere (code, nom, frais) VALUES (%s, %s, %s)",
            (filiere.code, filiere.nom, filiere.frais),
        )

    def modifier_filiere(self, filiere: Filiere) -> None:
        modifiees = self._ecrire(
            "UPDATE filiere SET nom = %s, frais = %s WHERE code = %s",
            (filiere.nom, filiere.frais, filiere.code),
        )
        if modifiees == 0:
            raise IntrouvableError(f"Filière inconnue : {filiere.code}")

    def obtenir_filiere(self, code: str) -> Filiere:
        lignes = self._lire("SELECT * FROM filiere WHERE code = %s", (code.upper(),))
        if not lignes:
            raise IntrouvableError(f"Filière inconnue : {code}")
        return Filiere(lignes[0]["code"], lignes[0]["nom"], lignes[0]["frais"])

    def lister_filieres(self) -> list[Filiere]:
        lignes = self._lire("SELECT * FROM filiere ORDER BY code")
        return [Filiere(r["code"], r["nom"], r["frais"]) for r in lignes]

    # --- étudiants ------------------------------------------------------
    def ajouter_etudiant(self, etudiant: Etudiant) -> None:
        self._ecrire(
            "INSERT INTO etudiant (matricule, nom, prenom) VALUES (%s, %s, %s)",
            (etudiant.matricule, etudiant.nom, etudiant.prenom),
        )

    def modifier_etudiant(self, etudiant: Etudiant) -> None:
        modifiees = self._ecrire(
            "UPDATE etudiant SET nom = %s, prenom = %s WHERE matricule = %s",
            (etudiant.nom, etudiant.prenom, etudiant.matricule),
        )
        if modifiees == 0:
            raise IntrouvableError(f"Étudiant inconnu : {etudiant.matricule}")

    def obtenir_etudiant(self, matricule: str) -> Etudiant:
        lignes = self._lire(
            "SELECT * FROM etudiant WHERE matricule = %s", (matricule.upper(),)
        )
        if not lignes:
            raise IntrouvableError(f"Étudiant inconnu : {matricule}")
        r = lignes[0]
        return Etudiant(r["matricule"], r["nom"], r["prenom"])

    def rechercher_etudiants(self, terme: str) -> list[Etudiant]:
        motif = f"%{terme.strip()}%"
        lignes = self._lire(
            "SELECT * FROM etudiant WHERE matricule ILIKE %s OR nom ILIKE %s "
            "OR prenom ILIKE %s ORDER BY nom, prenom",
            (motif, motif, motif),
        )
        return [Etudiant(r["matricule"], r["nom"], r["prenom"]) for r in lignes]

    # --- inscriptions ---------------------------------------------------
    def _construire_inscription(self, ligne: dict[str, Any]) -> Inscription:
        """Reconstitue une inscription (avec échéancier) depuis une ligne."""
        tranches = self._lire(
            "SELECT * FROM echeance WHERE inscription_id = %s ORDER BY numero",
            (ligne["id"],),
        )
        return Inscription(
            matricule=ligne["matricule"],
            code_filiere=ligne["code_filiere"],
            annee=ligne["annee"],
            frais_filiere=ligne["frais_filiere"],
            reduction=Reduction(ligne["reduction_pct"], ligne["motif_reduction"]),
            echeances=tuple(
                Echeance(t["numero"], t["date_limite"], t["montant"]) for t in tranches
            ),
            id=ligne["id"],
        )

    def _inserer_echeances(self, inscription_id: int, inscription: Inscription) -> None:
        """Insère l'échéancier (dans une transaction ouverte)."""
        with self._conn.cursor() as curseur:
            curseur.executemany(
                "INSERT INTO echeance (inscription_id, numero, date_limite, montant) "
                "VALUES (%s, %s, %s, %s)",
                [
                    (inscription_id, e.numero, e.date_limite, e.montant)
                    for e in inscription.echeances
                ],
            )

    def ajouter_inscription(self, inscription: Inscription) -> Inscription:
        try:
            with self._conn.transaction():
                ligne = self._conn.execute(
                    "INSERT INTO inscription (matricule, code_filiere, annee, "
                    "frais_filiere, reduction_pct, motif_reduction) "
                    "VALUES (%s, %s, %s, %s, %s, %s) RETURNING id",
                    (
                        inscription.matricule,
                        inscription.code_filiere,
                        inscription.annee,
                        inscription.frais_filiere,
                        inscription.reduction.pourcentage,
                        inscription.reduction.motif,
                    ),
                ).fetchone()
                if ligne is None:
                    raise StockageError("Identifiant d'inscription non attribué.")
                nouvel_id = int(ligne["id"])
                self._inserer_echeances(nouvel_id, inscription)
        except psycopg.IntegrityError as erreur:
            raise _traduire(erreur) from erreur
        except psycopg.Error as erreur:
            raise StockageError(str(erreur)) from erreur
        return inscription.avec_id(nouvel_id)

    def remplacer_inscription(self, inscription: Inscription) -> None:
        if inscription.id is None:
            raise DonneeInvalideError("Inscription sans identifiant.")
        try:
            with self._conn.transaction():
                modifiees = self._conn.execute(
                    "UPDATE inscription SET reduction_pct = %s, motif_reduction = %s "
                    "WHERE id = %s",
                    (
                        inscription.reduction.pourcentage,
                        inscription.reduction.motif,
                        inscription.id,
                    ),
                ).rowcount
                if modifiees == 0:
                    raise IntrouvableError(f"Inscription inconnue : {inscription.id}")
                self._conn.execute(
                    "DELETE FROM echeance WHERE inscription_id = %s", (inscription.id,)
                )
                self._inserer_echeances(inscription.id, inscription)
        except psycopg.IntegrityError as erreur:
            raise _traduire(erreur) from erreur
        except psycopg.Error as erreur:
            raise StockageError(str(erreur)) from erreur

    def obtenir_inscription(self, inscription_id: int) -> Inscription:
        lignes = self._lire("SELECT * FROM inscription WHERE id = %s", (inscription_id,))
        if not lignes:
            raise IntrouvableError(f"Inscription inconnue : {inscription_id}")
        return self._construire_inscription(lignes[0])

    def trouver_inscription(self, matricule: str, annee: str) -> Inscription | None:
        lignes = self._lire(
            "SELECT * FROM inscription WHERE matricule = %s AND annee = %s",
            (matricule.upper(), annee),
        )
        return self._construire_inscription(lignes[0]) if lignes else None

    def lister_inscriptions(self, annee: str | None = None) -> list[Inscription]:
        if annee is None:
            lignes = self._lire("SELECT * FROM inscription ORDER BY id")
        else:
            lignes = self._lire(
                "SELECT * FROM inscription WHERE annee = %s ORDER BY id", (annee,)
            )
        return [self._construire_inscription(r) for r in lignes]

    # --- versements -----------------------------------------------------
    def ajouter_versement(self, versement: Versement) -> Versement:
        try:
            with self._conn.transaction():
                ligne = self._conn.execute(
                    "INSERT INTO versement (inscription_id, montant, date_versement, "
                    "numero_recu) VALUES (%s, %s, %s, %s) RETURNING id",
                    (
                        versement.inscription_id,
                        versement.montant,
                        versement.date_versement,
                        versement.numero_recu,
                    ),
                ).fetchone()
        except psycopg.IntegrityError as erreur:
            raise _traduire(erreur) from erreur
        except psycopg.Error as erreur:
            raise StockageError(str(erreur)) from erreur
        if ligne is None:
            raise StockageError("Identifiant de versement non attribué.")
        return versement.avec_id(int(ligne["id"]))

    @staticmethod
    def _versement(ligne: dict[str, Any]) -> Versement:
        jour: date = ligne["date_versement"]
        return Versement(
            ligne["inscription_id"],
            ligne["montant"],
            jour,
            ligne["numero_recu"],
            aujourdhui=jour,
            id=ligne["id"],
        )

    def obtenir_versement(self, numero_recu: str) -> Versement:
        lignes = self._lire(
            "SELECT * FROM versement WHERE numero_recu = %s", (numero_recu.strip(),)
        )
        if not lignes:
            raise IntrouvableError(f"Reçu inconnu : {numero_recu}")
        return self._versement(lignes[0])

    def lister_versements(self, inscription_id: int | None = None) -> list[Versement]:
        if inscription_id is None:
            lignes = self._lire("SELECT * FROM versement ORDER BY date_versement, id")
        else:
            lignes = self._lire(
                "SELECT * FROM versement WHERE inscription_id = %s "
                "ORDER BY date_versement, id",
                (inscription_id,),
            )
        return [self._versement(r) for r in lignes]

    def total_verse(self, inscription_id: int) -> int:
        lignes = self._lire(
            "SELECT COALESCE(SUM(montant), 0) AS total FROM versement "
            "WHERE inscription_id = %s",
            (inscription_id,),
        )
        return int(lignes[0]["total"])

    def prochain_numero_versement(self) -> int:
        lignes = self._lire("SELECT COALESCE(MAX(id), 0) + 1 AS suivant FROM versement")
        return int(lignes[0]["suivant"])

    def fermer(self) -> None:
        self._conn.close()
