# Scolarité — inscriptions et frais de scolarité

Projet intégrateur de Programmation Python (Université Islamique du Niger, Bachelor 3, 2026-2027) — **Sujet 1 : Inscriptions et frais de scolarité**.

Application en terminal qui gère les inscriptions annuelles des étudiants et le suivi du paiement des frais, réglés en plusieurs versements.



## Membres du groupe

- Membre A : Mahaman Sani Raissa
- Membre B : Hama Maliki Rakiatou

## Installation et lancement

Python 3.14 et [uv](https://docs.astral.sh/uv/) sont nécessaires.

```bash
uv sync                      # installe le projet et ses dépendances
uv run scolarite-donnees     # (facultatif) crée demo.db avec ~36 inscriptions fictives
SCOLARITE_DB=demo.db uv run scolarite     # lance le menu
```

Variables d'environnement : `SCOLARITE_STOCKAGE` (`sqlite` par défaut, ou `postgres`), `SCOLARITE_DB` (base SQLite, défaut `scolarite.db`), `SCOLARITE_PG_DSN` (connexion PostgreSQL), `SCOLARITE_SORTIES` (dossier des exports et graphiques, défaut `sorties/`).

### Stockage PostgreSQL (extension)

SQLite reste le stockage par défaut. PostgreSQL est un second stockage qui respecte le même contrat (`Stockage`) ; on le choisit par variable d'environnement.

```bash
uv sync --extra postgres
export SCOLARITE_STOCKAGE=postgres
export SCOLARITE_PG_DSN="postgresql://utilisateur:motdepasse@localhost:5432/scolarite"   # jamais dans le dépôt
uv run scolarite
```

Tests PostgreSQL (ignorés par défaut) : pointer `SCOLARITE_TEST_PG_DSN` vers une base **jetable**, puis `uv run pytest tests/test_postgres.py`.

Au lancement, une courte animation du groupe **Akatsuki** s'affiche (nuage rouge en ASCII). Elle ne se joue que dans un vrai terminal et se coupe avec Ctrl+C ou `SCOLARITE_SANS_INTRO=1`.

## Fonctions

| Fonction | Où |
|---|---|
| Menu qui se réaffiche, saisies incorrectes sans trace d'appels | `menu.py` |
| 4 sortes d'objets liés : étudiant, filière, inscription, versement | `domaine.py` |
| Ajouter / rechercher / lister / modifier | `registre.py`, menu 1 à 11 |
| Import CSV (lignes fautives écartées avec leur numéro) | `importation.py` |
| Export bilan (CSV), reçu (JSON), retards (CSV) | `exports.py` |
| Statistiques pandas + 2 graphiques Matplotlib | `statistiques.py` |
| Tâche automatique (argparse, logging, code de retour) | `taches.py` |

### Règles de gestion

1. Un étudiant n'a qu'une inscription par année universitaire.
2. Le total des versements ne dépasse jamais les frais dus.
3. Un versement est strictement positif et sa date n'est pas dans le futur.
4. Une inscription est « validée » dès la première tranche réglée, « soldée » quand tout est payé.
5. Une réduction exige un motif (0 à 90 %) et ne peut pas passer sous le montant déjà versé.

### Extensions réalisées

- **Échéancier de tranches** (1 à 6 tranches espacées de 30 jours, reste ajouté à la première) et détection des retards.
- **Reçu numéroté** (`R2026-00001`) à chaque versement, exportable en JSON.
- **Réductions** avec motif, recalcul automatique du dû et de l'échéancier.

## Tâche automatique

```bash
uv run scolarite-retards --db demo.db --sortie sorties/retards.csv --journal scolarite.log
```

Options : `--db`, `--sortie`, `--date AAAA-MM-JJ`, `--journal`, `-v`. Codes de retour : `0` succès, `1` erreur applicative, `2` options invalides. Planification hebdomadaire (cron, lundi 7 h) : `0 7 * * 1 cd /chemin/projet && uv run scolarite-retards`.

## Architecture

```
src/scolarite/
  exceptions.py   hiérarchie d'exceptions (base : ScolariteError)
  domaine.py      classes qui protègent leurs données, Enum, dataclasses (aucun print/input/SQL)
  stockage.py     classe abstraite Stockage + SqliteStockage (requêtes paramétrées, PK/FK/CHECK)
  stockage_postgres.py  PostgresStockage (extension)   fabrique.py  choix du stockage
  registre.py     règles de gestion (service)
  importation.py  exports.py  statistiques.py  taches.py  donnees.py
  affichage.py    mise en forme du texte     intro.py  animation Akatsuki
  menu.py         programme principal
tests/            pytest, bases et fichiers temporaires uniquement
```

Choix à savoir justifier en soutenance : montants en entiers (pas de flottants) ; les frais de la filière sont **copiés** dans l'inscription (modifier une filière ne change pas les inscriptions passées) ; le statut est **calculé** à partir des versements plutôt que stocké (pas d'incohérence possible) ; les reçus ne sont pas modifiables.

## Qualité

```bash
uv run pytest --cov=scolarite --cov-report=term-missing
uv run ruff format          # une fois, avant le premier commit
uv run ruff check
uv run ruff format --check
uv run mypy src
```

## Données

Toutes les données sont fictives (noms et matricules inventés), générées par `scolarite-donnees`.
