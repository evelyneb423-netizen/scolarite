# SCOLARITÉ

### Application de gestion des inscriptions et des frais de scolarité

**Une solution informatique pour simplifier la gestion académique et financière d'un établissement universitaire.**

---

## À propos du projet

Scolarité est une application développée en Python dans le cadre d'un projet intégrateur en ingénierie informatique à l'Université Islamique au Niger (UIN).

Elle a pour objectif de faciliter la gestion administrative et financière d'un établissement universitaire en centralisant les informations relatives aux étudiants, aux filières, aux inscriptions et aux frais de scolarité.

Grâce à son interface en ligne de commande, elle permet d'effectuer les opérations courantes de gestion, de suivre les paiements et d'exploiter les données enregistrées.

## Aperçu de l'application

Voici le menu principal de Scolarité, qui donne accès aux différentes fonctionnalités du système.

![Menu principal de Scolarité](docs/menu-principal.png)

---

## Fonctionnalités

L'application regroupe ses fonctionnalités en quatre grands domaines.

### 01 — Gestion académique

Ce volet concerne l'organisation et le suivi des informations académiques.

- **Gestion des filières :** création, consultation et modification des filières.
- **Gestion des étudiants :** ajout, recherche et modification des dossiers étudiants.
- **Gestion des inscriptions :** enregistrement et consultation des inscriptions universitaires.

### 02 — Gestion financière

Ce volet permet d'assurer le suivi des frais de scolarité et des opérations financières.

- **Réductions :** application de réductions sur les frais de scolarité.
- **Versements :** enregistrement des paiements effectués par les étudiants.
- **Situation financière :** consultation de la situation des paiements d'une inscription.
- **Retards de paiement :** identification des étudiants ayant des paiements en retard.

### 03 — Gestion des données

Ce volet facilite le traitement et l'exploitation des informations.

- **Importation des données :** intégration des inscriptions à partir de fichiers CSV.
- **Exportation des données :** production de bilans au format CSV.
- **Génération des reçus :** création de reçus au format JSON.

### 04 — Statistiques et visualisation

Ce volet permet d'obtenir une meilleure visibilité sur les données de gestion.

- Consultation des statistiques relatives aux inscriptions et aux paiements.
- Génération de graphiques pour faciliter l'analyse des données.

---

## Technologies et outils

Le développement de Scolarité repose sur plusieurs technologies complémentaires.

**Langage de programmation**
- Python : développement de la logique applicative.

**Bases de données**
- SQLite : stockage des données par défaut.
- PostgreSQL : solution de stockage alternative.

**Traitement et visualisation des données**
- Pandas : manipulation et traitement des données.
- Matplotlib : création des graphiques.

**Qualité et tests**
- Pytest : automatisation des tests.
- Ruff : analyse et contrôle de la qualité du code.
- Mypy : vérification statique des types.

**Gestion du projet**
- uv : gestion des dépendances et de l'environnement Python.
- Git et GitHub : gestion des versions et collaboration.

---

## Installation et configuration

### Prérequis

Avant de commencer, installer les outils suivants :

- Python 3.14
- Git
- uv

### 1. Récupérer le projet

```bash
git clone https://github.com/evelyneb423-netizen/scolarite.git
```

### 2. Accéder au dossier

```bash
cd scolarite
```

### 3. Installer les dépendances

```bash
uv sync
```

Pour installer également les dépendances PostgreSQL :

```bash
uv sync --extra postgres
```

---

## Démarrage de l'application

Une fois les dépendances installées, lancer l'application avec :

```bash
uv run scolarite
```

Par défaut, Scolarité utilise SQLite comme système de stockage.

Le menu principal s'affiche et permet d'accéder aux différentes opérations disponibles.

---

## Utilisation de PostgreSQL

PostgreSQL peut être utilisé comme solution de stockage alternative.

Après avoir installé les dépendances correspondantes, configurer les variables d'environnement :

```bash
export SCOLARITE_STOCKAGE=postgres
export SCOLARITE_PG_DSN="postgresql://utilisateur:mot_de_passe@localhost:5432/nom_base"
```

Lancer ensuite l'application :

```bash
uv run scolarite
```

Pour revenir à SQLite :

```bash
unset SCOLARITE_STOCKAGE
unset SCOLARITE_PG_DSN
```

---

## Tests et vérification

Le projet dispose de tests automatisés pour contrôler le bon fonctionnement de ses fonctionnalités.

**Lancer l'ensemble des tests :**

```bash
uv run pytest
```

**Vérifier la qualité du code avec Ruff :**

```bash
uv run ruff check .
```

**Vérifier les annotations de types avec Mypy :**

```bash
uv run mypy src
```

### Tests PostgreSQL

Les tests PostgreSQL nécessitent une base de données de test dédiée et la variable d'environnement `SCOLARITE_TEST_PG_DSN`.

Exemple :

```bash
SCOLARITE_TEST_PG_DSN="postgresql://utilisateur:mot_de_passe@localhost:5432/scolarite_test" uv run --no-sync pytest tests/test_postgres.py -v
```

**Important :** ces tests suppriment et recréent certaines tables. Il faut impérativement utiliser une base de test jetable et ne jamais les exécuter sur une base contenant des données importantes.

---

## Équipe de développement

### Équipe AKATSUKI

**Membres :**
- Raïssa Mahamane Sani
- Hama Maliki Rakia

Établissement : Université Islamique au Niger (UIN)

Formation : Ingénierie informatique

**Projet :** Projet intégrateur en Python



Projet académique réalisé par l'équipe AKATSUKI.

