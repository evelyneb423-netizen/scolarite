"""Programme principal : menu en ligne de commande."""

from __future__ import annotations

import os
from collections.abc import Callable
from datetime import date
from pathlib import Path

from scolarite import affichage, exports, statistiques
from scolarite.exceptions import DonneeInvalideError, ScolariteError
from scolarite.fabrique import creer_stockage
from scolarite.importation import importer_inscriptions
from scolarite.intro import intro_activee, jouer_intro
from scolarite.registre import Registre, annee_universitaire


class Menu:
    """Menu interactif ; la saisie et l'affichage sont injectables (tests)."""

    def __init__(
        self,
        registre: Registre,
        dossier_sorties: str | Path = "sorties",
        lire: Callable[[str], str] = input,
        ecrire: Callable[[str], None] = print,
    ) -> None:
        self._registre = registre
        self._sorties = Path(dossier_sorties)
        self._lire = lire
        self._ecrire = ecrire
        self._actions: dict[str, tuple[str, Callable[[], None]]] = {
            "1": ("Ajouter une filière", self._ajouter_filiere),
            "2": ("Lister les filières", self._lister_filieres),
            "3": ("Modifier une filière", self._modifier_filiere),
            "4": ("Ajouter un étudiant", self._ajouter_etudiant),
            "5": ("Rechercher un étudiant", self._rechercher_etudiant),
            "6": ("Modifier un étudiant", self._modifier_etudiant),
            "7": ("Inscrire un étudiant", self._inscrire),
            "8": ("Lister les inscriptions", self._lister_inscriptions),
            "9": ("Appliquer une réduction", self._reduction),
            "10": ("Enregistrer un versement", self._versement),
            "11": ("Situation d'une inscription", self._situation),
            "12": ("Importer un CSV d'inscriptions", self._importer),
            "13": ("Exporter le bilan (CSV)", self._exporter_bilan),
            "14": ("Exporter un reçu (JSON)", self._exporter_recu),
            "15": ("Statistiques et graphiques", self._statistiques),
            "16": ("Étudiants en retard de paiement", self._retards),
        }

    # --- saisie ---------------------------------------------------------
    def _saisir(self, invite: str, defaut: str | None = None) -> str:
        """Lit une ligne ; retourne ``defaut`` si la ligne est vide."""
        suffixe = f" [{defaut}]" if defaut else ""
        texte = self._lire(f"{invite}{suffixe} : ").strip()
        return texte if texte or defaut is None else defaut

    def _saisir_entier(self, invite: str, defaut: int | None = None) -> int:
        """Lit un entier ; refuse proprement toute autre saisie."""
        texte = self._saisir(invite, None if defaut is None else str(defaut))
        try:
            return int(texte)
        except ValueError:
            raise DonneeInvalideError(f"Nombre entier attendu : {texte!r}") from None

    def _saisir_date(self, invite: str) -> date | None:
        """Lit une date AAAA-MM-JJ (vide = aujourd'hui, retourné None)."""
        texte = self._saisir(f"{invite} (AAAA-MM-JJ, vide = aujourd'hui)", "")
        if not texte:
            return None
        try:
            return date.fromisoformat(texte)
        except ValueError:
            raise DonneeInvalideError(f"Date invalide : {texte!r}") from None

    # --- boucle ---------------------------------------------------------
    def _afficher_menu(self) -> None:
        self._ecrire("\n=== Scolarité : inscriptions et frais ===")
        for cle, (libelle, _) in self._actions.items():
            self._ecrire(f"{cle:>3}. {libelle}")
        self._ecrire("  0. Quitter")

    def executer(self) -> None:
        """Affiche le menu après chaque opération jusqu'à « 0 »."""
        while True:
            self._afficher_menu()
            choix = self._saisir("Votre choix")
            if choix == "0":
                self._ecrire("Au revoir.")
                return
            action = self._actions.get(choix)
            if action is None:
                self._ecrire("Choix inconnu : entrez un numéro du menu.")
                continue
            try:
                action[1]()
            except ScolariteError as erreur:
                self._ecrire(f"Erreur : {erreur}")

    # --- actions --------------------------------------------------------
    def _ajouter_filiere(self) -> None:
        code = self._saisir("Code (ex. INFO)")
        nom = self._saisir("Nom")
        frais = self._saisir_entier("Frais annuels (FCFA)")
        filiere = self._registre.creer_filiere(code, nom, frais)
        self._ecrire(f"Filière créée : {filiere.code}.")

    def _lister_filieres(self) -> None:
        lignes = [
            [f.code, f.nom, affichage.montant(f.frais)]
            for f in self._registre.lister_filieres()
        ]
        self._ecrire(affichage.tableau(["Code", "Nom", "Frais"], lignes))

    def _modifier_filiere(self) -> None:
        code = self._saisir("Code de la filière")
        actuelle = self._registre.obtenir_filiere(code)
        nom = self._saisir("Nouveau nom", actuelle.nom)
        frais = self._saisir_entier("Nouveaux frais", actuelle.frais)
        self._registre.modifier_filiere(code, nom, frais)
        self._ecrire("Filière modifiée (les inscriptions existantes ne changent pas).")

    def _ajouter_etudiant(self) -> None:
        matricule = self._saisir("Matricule")
        nom = self._saisir("Nom")
        prenom = self._saisir("Prénom")
        etudiant = self._registre.creer_etudiant(matricule, nom, prenom)
        self._ecrire(f"Étudiant créé : {etudiant.matricule}.")

    def _rechercher_etudiant(self) -> None:
        terme = self._saisir("Recherche (matricule, nom ou prénom)")
        lignes = [
            [e.matricule, e.nom, e.prenom]
            for e in self._registre.rechercher_etudiants(terme)
        ]
        self._ecrire(affichage.tableau(["Matricule", "Nom", "Prénom"], lignes))

    def _modifier_etudiant(self) -> None:
        matricule = self._saisir("Matricule")
        actuel = self._registre.obtenir_etudiant(matricule)
        nom = self._saisir("Nouveau nom", actuel.nom)
        prenom = self._saisir("Nouveau prénom", actuel.prenom)
        self._registre.modifier_etudiant(matricule, nom, prenom)
        self._ecrire("Étudiant modifié.")

    def _inscrire(self) -> None:
        matricule = self._saisir("Matricule de l'étudiant")
        code = self._saisir("Code de la filière")
        annee = self._saisir(
            "Année universitaire",
            annee_universitaire(self._registre.aujourdhui()),
        )
        tranches = self._saisir_entier("Nombre de tranches (1 à 6)", 3)
        pourcentage = self._saisir_entier("Réduction en % (0 = aucune)", 0)
        motif = self._saisir("Motif de la réduction", "") if pourcentage else ""
        inscription = self._registre.inscrire(
            matricule, code, annee, tranches, pourcentage, motif
        )
        self._ecrire(
            f"Inscription n°{inscription.id} créée : "
            f"{affichage.montant(inscription.frais_dus)} à payer en "
            f"{len(inscription.echeances)} tranche(s)."
        )

    def _lister_inscriptions(self) -> None:
        annee = self._saisir("Année (vide = toutes)", "") or None
        self._ecrire(affichage.tableau_situations(self._registre.situations(annee)))

    def _reduction(self) -> None:
        numero = self._saisir_entier("N° d'inscription")
        pourcentage = self._saisir_entier("Nouvelle réduction en % (0 = retirer)")
        motif = self._saisir("Motif", "") if pourcentage else ""
        inscription = self._registre.appliquer_reduction(numero, pourcentage, motif)
        self._ecrire(
            f"Nouveau montant dû : {affichage.montant(inscription.frais_dus)}."
        )

    def _versement(self) -> None:
        numero = self._saisir_entier("N° d'inscription")
        montant = self._saisir_entier("Montant versé (FCFA)")
        jour = self._saisir_date("Date du versement")
        versement = self._registre.enregistrer_versement(numero, montant, jour)
        situation = self._registre.situation(numero)
        self._ecrire(
            f"Versement enregistré. Reçu {versement.numero_recu}. "
            f"Reste à payer : {affichage.montant(situation.reste)} "
            f"({situation.statut.value})."
        )

    def _situation(self) -> None:
        numero = self._saisir_entier("N° d'inscription")
        situation = self._registre.situation(numero)
        versements = [
            (v.numero_recu, v.date_versement.isoformat(), v.montant)
            for v in self._registre.lister_versements(numero)
        ]
        self._ecrire(affichage.detail_situation(situation, versements))

    def _importer(self) -> None:
        chemin = self._saisir("Chemin du fichier CSV", "data/inscriptions_exemple.csv")
        rapport = importer_inscriptions(self._registre, chemin)
        self._ecrire(f"{rapport.importees} ligne(s) importée(s).")
        for numero, message in rapport.erreurs:
            self._ecrire(f"  ligne {numero} écartée : {message}")

    def _exporter_bilan(self) -> None:
        bilan = statistiques.bilan_par_filiere(
            statistiques.inscriptions_dataframe(self._registre)
        )
        chemin = exports.exporter_bilan_csv(bilan, self._sorties / "bilan.csv")
        self._ecrire(f"Bilan exporté : {chemin}")

    def _exporter_recu(self) -> None:
        numero = self._saisir("Numéro de reçu (ex. R2026-00001)")
        chemin = exports.exporter_recu_json(
            self._registre, numero, self._sorties / f"recu_{numero}.json"
        )
        self._ecrire(f"Reçu exporté : {chemin}")

    def _statistiques(self) -> None:
        inscriptions = statistiques.inscriptions_dataframe(self._registre)
        bilan = statistiques.bilan_par_filiere(inscriptions)
        self._ecrire(affichage.tableau_bilan(bilan))
        if inscriptions.empty:
            return
        self._ecrire(
            "Taux de recouvrement global : "
            f"{statistiques.taux_recouvrement_global(inscriptions)} %"
        )
        cumul = statistiques.versements_cumules_par_mois(
            statistiques.versements_dataframe(self._registre)
        )
        graphique = statistiques.tracer_versements_cumules(
            cumul, self._sorties / "versements_cumules.png"
        )
        barres = statistiques.tracer_recouvrement(
            bilan, self._sorties / "recouvrement.png"
        )
        self._ecrire(f"Graphiques enregistrés : {graphique}, {barres}")

    def _retards(self) -> None:
        self._ecrire(affichage.tableau_retards(self._registre.retards()))


def main() -> int:
    """Point d'entrée de la commande ``scolarite``."""
    try:
        stockage = creer_stockage()
    except ScolariteError as erreur:
        print(f"Erreur fatale : {erreur}")
        return 1
    menu = Menu(Registre(stockage), os.environ.get("SCOLARITE_SORTIES", "sorties"))
    try:
        if intro_activee():
            jouer_intro()
        menu.executer()
    except EOFError, KeyboardInterrupt:
        print("\nInterruption : fermeture du programme.")
    except ScolariteError as erreur:
        print(f"Erreur fatale : {erreur}")
        return 1
    finally:
        stockage.fermer()
    return 0
