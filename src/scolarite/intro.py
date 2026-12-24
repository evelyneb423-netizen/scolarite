"""Animation d'introduction du groupe Akatsuki (affichage uniquement).

Un nuage rouge dessiné en ASCII apparaît ligne par ligne, puis le nom du groupe
s'écrit lettre par lettre. L'animation dure environ deux secondes, s'interrompt
avec Ctrl+C et ne se joue que dans un vrai terminal.

Pour la désactiver : définir la variable d'environnement SCOLARITE_SANS_INTRO.
"""

from __future__ import annotations

import os
import sys
import time
from collections.abc import Callable

ROUGE = "\033[91m"
BLANC = "\033[97m"
GRIS = "\033[90m"
REINITIALISER = "\033[0m"

NUAGE = (
    r"            .-~~~-.            ",
    r"    .- ~ ~-(       )_ _        ",
    r"   /                    ~ -.   ",
    r"  |                         \  ",
    r"   \                        .' ",
    r"     ~- . _____________ . -~   ",
)
TITRE = "AKATSUKI"
SOUS_TITRE = "Gestion des inscriptions et des frais de scolarité"


def _ecrire_stdout(texte: str) -> None:
    """Écrit sur la sortie standard, sans saut de ligne ajouté, et vide le tampon."""
    sys.stdout.write(texte)
    sys.stdout.flush()


def intro_activee() -> bool:
    """Vrai si l'animation doit se jouer : vrai terminal et pas désactivée."""
    if os.environ.get("SCOLARITE_SANS_INTRO"):
        return False
    return sys.stdout.isatty()


def jouer_intro(
    ecrire: Callable[[str], None] = _ecrire_stdout,
    pause: Callable[[float], None] = time.sleep,
) -> None:
    """Joue l'animation. ``ecrire`` et ``pause`` sont injectables pour les tests."""
    if os.name == "nt":
        os.system("")  # active les codes de couleur ANSI dans la console Windows
    try:
        ecrire("\n")
        for ligne in NUAGE:
            ecrire(f"   {ROUGE}{ligne}{REINITIALISER}\n")
            pause(0.09)
        ecrire(f"\n   {GRIS}~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~{REINITIALISER}\n   ")
        for lettre in TITRE:
            ecrire(f"{ROUGE}{lettre} {REINITIALISER}")
            pause(0.08)
        ecrire("\n")
        pause(0.2)
        ecrire(f"   {BLANC}{SOUS_TITRE}{REINITIALISER}\n\n")
        pause(0.6)
    except KeyboardInterrupt:
        ecrire(f"{REINITIALISER}\n")
