"""Objets métier : filières, étudiants, inscriptions, échéanciers, versements.

Ce module ne contient ni affichage, ni saisie, ni SQL. Les montants sont des
entiers (francs CFA). Chaque classe refuse les valeurs incohérentes.
"""

from __future__ import annotations

import re
from enum import Enum

from scolarite.exceptions import DonneeInvalideError

INTERVALLE_TRANCHES_JOURS = 30
NB_TRANCHES_MAX = 6
REDUCTION_MAX = 90

_MATRICULE = re.compile(r"^[A-Z0-9]{4,12}$")
_CODE_FILIERE = re.compile(r"^[A-Z]{2,8}$")
_ANNEE = re.compile(r"^(\d{4})-(\d{4})$")


def _texte(valeur: str, champ: str) -> str:
    """Retourne le texte sans espaces superflus, ou refuse une valeur vide."""
    nettoye = valeur.strip() if isinstance(valeur, str) else ""
    if not nettoye:
        raise DonneeInvalideError(f"Le champ « {champ} » ne peut pas être vide.")
    return nettoye


def _montant(valeur: int, champ: str) -> int:
    """Refuse tout montant qui n'est pas un entier strictement positif."""
    if isinstance(valeur, bool) or not isinstance(valeur, int) or valeur <= 0:
        raise DonneeInvalideError(
            f"Le champ « {champ} » doit être un entier strictement positif."
        )
    return valeur


def valider_annee(annee: str) -> str:
    """Valide une année universitaire de la forme « 2026-2027 »."""
    correspondance = _ANNEE.match(annee.strip()) if isinstance(annee, str) else None
    if correspondance is None or int(correspondance[2]) != int(correspondance[1]) + 1:
        raise DonneeInvalideError(
            "Année universitaire invalide : attendu « AAAA-AAAA » (ex. 2026-2027)."
        )
    return annee.strip()


class StatutInscription(Enum):
    """État d'une inscription au regard des paiements."""

    EN_ATTENTE = "en attente"
    VALIDEE = "validée"
    SOLDEE = "soldée"


class Filiere:
    """Une filière et ses frais de scolarité annuels."""

    def __init__(self, code: str, nom: str, frais: int) -> None:
        code = code.strip().upper() if isinstance(code, str) else ""
        if not _CODE_FILIERE.match(code):
            raise DonneeInvalideError(
                "Code de filière invalide : 2 à 8 lettres majuscules attendues."
            )
        self._code = code
        self.nom = nom
        self.frais = frais

    @property
    def code(self) -> str:
        """Code unique de la filière (non modifiable)."""
        return self._code

    @property
    def nom(self) -> str:
        """Nom complet de la filière."""
        return self._nom

    @nom.setter
    def nom(self, valeur: str) -> None:
        self._nom = _texte(valeur, "nom")

    @property
    def frais(self) -> int:
        """Frais annuels (FCFA)."""
        return self._frais

    @frais.setter
    def frais(self, valeur: int) -> None:
        self._frais = _montant(valeur, "frais")

    def __repr__(self) -> str:
        return f"Filiere({self._code!r}, {self._nom!r}, {self._frais})"


class Etudiant:
    """Un étudiant identifié par son matricule."""

    def __init__(self, matricule: str, nom: str, prenom: str) -> None:
        matricule = matricule.strip().upper() if isinstance(matricule, str) else ""
        if not _MATRICULE.match(matricule):
            raise DonneeInvalideError(
                "Matricule invalide : 4 à 12 lettres majuscules ou chiffres."
            )
        self._matricule = matricule
        self.nom = nom
        self.prenom = prenom

    @property
    def matricule(self) -> str:
        """Matricule unique (non modifiable)."""
        return self._matricule

    @property
    def nom(self) -> str:
        """Nom de famille."""
        return self._nom

    @nom.setter
    def nom(self, valeur: str) -> None:
        self._nom = _texte(valeur, "nom").upper()

    @property
    def prenom(self) -> str:
        """Prénom."""
        return self._prenom

    @prenom.setter
    def prenom(self, valeur: str) -> None:
        self._prenom = _texte(valeur, "prénom").title()

    def __repr__(self) -> str:
        return f"Etudiant({self._matricule!r}, {self._nom!r}, {self._prenom!r})"
