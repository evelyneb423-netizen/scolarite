"""Hiérarchie d'exceptions propre à l'application."""


class ScolariteError(Exception):
    """Exception de base de l'application."""


class DonneeInvalideError(ScolariteError):
    """Une valeur fournie est incohérente ou mal formée."""


class IntrouvableError(ScolariteError):
    """L'objet demandé n'existe pas."""


class DoublonError(ScolariteError):
    """L'objet existe déjà."""


class InscriptionExistanteError(DoublonError):
    """L'étudiant est déjà inscrit pour cette année universitaire."""


class SurpaiementError(ScolariteError):
    """Le versement ferait dépasser les frais dus."""


class StockageError(ScolariteError):
    """Erreur technique du stockage (base de données)."""


class ImportationError(ScolariteError):
    """Le fichier d'importation est inutilisable."""


class ExportationError(ScolariteError):
    """Le fichier d'exportation n'a pas pu être écrit."""
