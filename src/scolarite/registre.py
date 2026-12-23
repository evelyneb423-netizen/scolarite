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

    # --- inscriptions ---------------------------------------------------
    def inscrire(
        self,
        matricule: str,
        code_filiere: str,
        annee: str,
        nb_tranches: int = 3,
        pourcentage: int = 0,
        motif: str = "",
        date_debut: date | None = None,
    ) -> Inscription:
        """Inscrit un étudiant pour une année et génère son échéancier."""
        etudiant = self._stockage.obtenir_etudiant(matricule)
        filiere = self._stockage.obtenir_filiere(code_filiere)
        annee = valider_annee(annee)
        if self._stockage.trouver_inscription(etudiant.matricule, annee) is not None:
            raise InscriptionExistanteError(
                f"{etudiant.matricule} est déjà inscrit pour {annee}."
            )
        reduction = Reduction(pourcentage, motif)
        frais_dus = reduction.appliquer(filiere.frais)
        echeances = calculer_echeancier(
            frais_dus, nb_tranches, date_debut or self._aujourdhui()
        )
        inscription = Inscription(
            etudiant.matricule,
            filiere.code,
            annee,
            filiere.frais,
            reduction,
            echeances,
        )
        return self._stockage.ajouter_inscription(inscription)

    def appliquer_reduction(
        self, inscription_id: int, pourcentage: int, motif: str = ""
    ) -> Inscription:
        """Change la réduction et recalcule l'échéancier."""
        actuelle = self._stockage.obtenir_inscription(inscription_id)
        reduction = Reduction(pourcentage, motif)
        nouveaux_frais = reduction.appliquer(actuelle.frais_filiere)
        verse = self._stockage.total_verse(inscription_id)
        if verse > nouveaux_frais:
            raise SurpaiementError(
                f"Réduction refusée : {verse} déjà versés, "
                f"supérieur aux nouveaux frais ({nouveaux_frais})."
            )
        echeances = calculer_echeancier(
            nouveaux_frais, len(actuelle.echeances), actuelle.echeances[0].date_limite
        )
        modifiee = Inscription(
            actuelle.matricule,
            actuelle.code_filiere,
            actuelle.annee,
            actuelle.frais_filiere,
            reduction,
            echeances,
            actuelle.id,
        )
        self._stockage.remplacer_inscription(modifiee)
        return modifiee

    def obtenir_inscription(self, inscription_id: int) -> Inscription:
        """Retourne une inscription."""
        return self._stockage.obtenir_inscription(inscription_id)

    # --- versements -----------------------------------------------------
    def enregistrer_versement(
        self,
        inscription_id: int,
        montant: int,
        date_versement: date | None = None,
    ) -> Versement:
        """Enregistre un versement et émet un reçu numéroté."""
        inscription = self._stockage.obtenir_inscription(inscription_id)
        jour = date_versement or self._aujourdhui()
        rang = self._stockage.prochain_numero_versement()
        versement = Versement(
            inscription_id,
            montant,
            jour,
            f"R{jour.year}-{rang:05d}",
            aujourdhui=self._aujourdhui(),
        )
        reste = inscription.reste(self._stockage.total_verse(inscription_id))
        if montant > reste:
            raise SurpaiementError(
                f"Versement refusé : il ne reste que {reste} à payer."
            )
        return self._stockage.ajouter_versement(versement)

    def obtenir_versement(self, numero_recu: str) -> Versement:
        """Retourne un versement par son numéro de reçu."""
        return self._stockage.obtenir_versement(numero_recu)

    def lister_versements(self, inscription_id: int | None = None) -> list[Versement]:
        """Liste les versements (d'une inscription ou de toutes)."""
        return self._stockage.lister_versements(inscription_id)

    # --- situations et retards ------------------------------------------
    def situation(self, inscription_id: int) -> Situation:
        """Situation financière d'une inscription."""
        return self._situation_de(self._stockage.obtenir_inscription(inscription_id))

    def _situation_de(self, inscription: Inscription) -> Situation:
        """Construit la situation d'une inscription déjà chargée."""
        assert inscription.id is not None
        verse = self._stockage.total_verse(inscription.id)
        return Situation(
            inscription=inscription,
            etudiant=self._stockage.obtenir_etudiant(inscription.matricule),
            filiere=self._stockage.obtenir_filiere(inscription.code_filiere),
            total_verse=verse,
            reste=inscription.reste(verse),
            statut=inscription.statut(verse),
            montant_en_retard=inscription.montant_en_retard(verse, self._aujourdhui()),
        )

    def situations(self, annee: str | None = None) -> list[Situation]:
        """Situations de toutes les inscriptions (d'une année si précisée)."""
        return [
            self._situation_de(i) for i in self._stockage.lister_inscriptions(annee)
        ]

    def retards(self) -> list[Retard]:
        """Étudiants en retard de paiement, du plus gros retard au plus petit."""
        aujourdhui = self._aujourdhui()
        resultat: list[Retard] = []
        for situation in self.situations():
            en_retard = situation.inscription.echeances_en_retard(
                situation.total_verse, aujourdhui
            )
            if not en_retard:
                continue
            resultat.append(
                Retard(
                    matricule=situation.etudiant.matricule,
                    nom=situation.etudiant.nom,
                    prenom=situation.etudiant.prenom,
                    code_filiere=situation.filiere.code,
                    annee=situation.inscription.annee,
                    montant_en_retard=situation.montant_en_retard,
                    echeance_la_plus_ancienne=en_retard[0].date_limite,
                )
            )
        return sorted(resultat, key=lambda r: (-r.montant_en_retard, r.matricule))
