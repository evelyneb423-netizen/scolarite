"""Tests de l'animation d'introduction (aucune attente réelle)."""

from __future__ import annotations

import os
import re

from scolarite.intro import REINITIALISER, TITRE, intro_activee, jouer_intro


def _sans_couleurs(texte: str) -> str:
    return re.sub(r"\033\[[0-9;]*m", "", texte)


def test_l_animation_ecrit_le_nom_du_groupe() -> None:
    sortie: list[str] = []
    jouer_intro(sortie.append, lambda _secondes: None)
    texte = _sans_couleurs("".join(sortie)).replace(" ", "")
    assert TITRE in texte


def test_l_animation_marque_des_pauses() -> None:
    pauses: list[float] = []
    jouer_intro(lambda _texte: None, pauses.append)
    assert len(pauses) >= len(TITRE) and sum(pauses) < 5


def test_ctrl_c_interrompt_proprement() -> None:
    sortie: list[str] = []

    def pause_interrompue(_secondes: float) -> None:
        raise KeyboardInterrupt

    jouer_intro(sortie.append, pause_interrompue)
    assert sortie[-1].startswith(REINITIALISER)


def test_intro_desactivee_par_variable() -> None:
    os.environ["SCOLARITE_SANS_INTRO"] = "1"
    try:
        assert intro_activee() is False
    finally:
        del os.environ["SCOLARITE_SANS_INTRO"]
