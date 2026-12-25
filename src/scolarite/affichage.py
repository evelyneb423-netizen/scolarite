"""Mise en forme du texte affiché dans le terminal (aucune saisie, aucun print)."""

from __future__ import annotations

from collections.abc import Sequence

import pandas as pd

from scolarite.registre import Retard, Situation


def montant(valeur: int) -> str:
    """Formate un montant : 450000 -> « 450 000 FCFA »."""
    return f"{valeur:,}".replace(",", " ") + " FCFA"


def tableau(entetes: Sequence[str], lignes: Sequence[Sequence[str]]) -> str:
    """Construit un tableau texte aligné."""
    if not lignes:
        return "(aucun résultat)"
    largeurs = [
        max(len(entetes[i]), *(len(ligne[i]) for ligne in lignes))
        for i in range(len(entetes))
    ]

    def formater(cellules: Sequence[str]) -> str:
        return " | ".join(c.ljust(largeurs[i]) for i, c in enumerate(cellules))

    separateur = "-+-".join("-" * w for w in largeurs)
    return "\n".join([formater(entetes), separateur, *(formater(r) for r in lignes)])


def tableau_situations(situations: Sequence[Situation]) -> str:
    """Tableau récapitulatif des inscriptions."""
    lignes = [
        [
            str(s.inscription.id),
            s.etudiant.matricule,
            f"{s.etudiant.nom} {s.etudiant.prenom}",
            s.filiere.code,
            s.inscription.annee,
            montant(s.inscription.frais_dus),
            montant(s.total_verse),
            montant(s.reste),
            s.statut.value,
        ]
        for s in situations
    ]
    return tableau(
        [
            "N°",
            "Matricule",
            "Étudiant",
            "Filière",
            "Année",
            "Dû",
            "Versé",
            "Reste",
            "Statut",
        ],
        lignes,
    )


def detail_situation(
    situation: Situation, versements: Sequence[tuple[str, str, int]]
) -> str:
    """Fiche détaillée : réduction, échéancier et versements (reçu, date, montant)."""
    i = situation.inscription
    sorties = [
        f"Inscription n°{i.id} — {situation.etudiant.nom} {situation.etudiant.prenom}"
        f" ({situation.etudiant.matricule})",
        f"Filière : {situation.filiere.nom} ({situation.filiere.code}) — {i.annee}",
        f"Frais de la filière : {montant(i.frais_filiere)}",
    ]
    if i.reduction.pourcentage:
        sorties.append(f"Réduction : {i.reduction.pourcentage} % ({i.reduction.motif})")
    sorties += [
        f"Dû : {montant(i.frais_dus)} — Versé : {montant(situation.total_verse)}"
        f" — Reste : {montant(situation.reste)}",
        f"Statut : {situation.statut.value}",
        "",
        "Échéancier :",
        tableau(
            ["Tranche", "Date limite", "Montant"],
            [
                [str(e.numero), e.date_limite.isoformat(), montant(e.montant)]
                for e in i.echeances
            ],
        ),
        "",
        "Versements :",
        tableau(
            ["Reçu", "Date", "Montant"],
            [[recu, jour, montant(m)] for recu, jour, m in versements],
        ),
    ]
    return "\n".join(sorties)


def tableau_retards(retards: Sequence[Retard]) -> str:
    """Tableau des étudiants en retard de paiement."""
    return tableau(
        ["Matricule", "Étudiant", "Filière", "Retard", "Depuis le"],
        [
            [
                r.matricule,
                f"{r.nom} {r.prenom}",
                r.code_filiere,
                montant(r.montant_en_retard),
                r.echeance_la_plus_ancienne.isoformat(),
            ]
            for r in retards
        ],
    )


def tableau_bilan(bilan: pd.DataFrame) -> str:
    """Tableau du bilan par filière."""
    return tableau(
        ["Filière", "Dû", "Perçu", "Restant", "Recouvrement"],
        [
            [
                str(r["code_filiere"]),
                montant(int(r["du"])),
                montant(int(r["percu"])),
                montant(int(r["restant"])),
                f"{r['taux_recouvrement']} %",
            ]
            for r in bilan.to_dict("records")
        ],
    )
