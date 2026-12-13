import re

from django.db import models
from django.utils.functional import cached_property

from .cuisine import illustration, sans_accents

# Puces ou numérotation en début de ligne : "- ", "• ", "* ", "1. ", "2) ", "3 - "...
# La numérotation doit être suivie d'un espace pour ne pas abîmer "3-4 pommes" ou "2.5 kg".
_PREFIXE_LISTE = re.compile(r'^\s*(?:[-–•*·]+\s*|\d+\s*[.):\-–]\s+)')


def lignes_propres(texte: str) -> list[str]:
    """Découpe un texte libre en lignes non vides, sans puce ni numérotation."""
    lignes = []
    for ligne in (texte or '').splitlines():
        ligne = _PREFIXE_LISTE.sub('', ligne).strip()
        if ligne:
            lignes.append(ligne)
    return lignes


class Tag(models.Model):
    nom = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ['nom']

    def __str__(self):
        return self.nom


class Moment(models.Model):
    """Moment de la journée (Matin, Midi, Goûter, Soir), créé par migration."""

    code = models.SlugField(max_length=20, unique=True)
    libelle = models.CharField('libellé', max_length=50)
    ordre = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['ordre']

    def __str__(self):
        return self.libelle


class Recette(models.Model):
    nom = models.CharField(max_length=255)
    temps_preparation = models.PositiveSmallIntegerField('temps de préparation (min)', default=0)
    temps_cuisson = models.PositiveSmallIntegerField('temps de cuisson (min)', default=0)
    ingredients = models.TextField(
        'ingrédients',
        blank=True,
        help_text="Un ingrédient par ligne (ex : 2 courgettes)",
    )
    etapes = models.TextField('étapes', blank=True)
    tags = models.ManyToManyField(Tag, blank=True)
    moments = models.ManyToManyField(
        Moment,
        blank=True,
        related_name='recettes',
        help_text="Moments où la recette peut être proposée. Aucun = tous.",
    )
    lien_source = models.URLField(
        'lien source',
        max_length=500,
        blank=True,
        help_text="Lien vers la recette (Instagram, blog...)",
    )

    class Meta:
        ordering = ['nom']

    def __str__(self):
        return self.nom

    @property
    def temps_total(self):
        return self.temps_preparation + self.temps_cuisson

    @property
    def liste_ingredients(self) -> list[str]:
        return lignes_propres(self.ingredients)

    @property
    def liste_etapes(self) -> list[str]:
        return lignes_propres(self.etapes)

    @cached_property
    def illustration(self) -> dict:
        """Émoji et couleur de fond qui représentent la recette (voir cuisine.illustration)."""
        return illustration(self.nom)

    @property
    def texte_recherche(self) -> str:
        """Nom et ingrédients sans accents, pour la recherche instantanée de la liste."""
        return ' '.join(sans_accents(f"{self.nom} {self.ingredients}").split())


class Menu(models.Model):
    """Menu de la semaine généré. Un seul menu « courant » : le plus récent."""

    cree_le = models.DateTimeField('créé le', auto_now_add=True)

    class Meta:
        ordering = ['-cree_le']

    def __str__(self):
        return f"Menu du {self.cree_le:%d/%m/%Y}"


class Repas(models.Model):
    JOURS = [
        (0, 'Lundi'),
        (1, 'Mardi'),
        (2, 'Mercredi'),
        (3, 'Jeudi'),
        (4, 'Vendredi'),
        (5, 'Samedi'),
        (6, 'Dimanche'),
    ]

    menu = models.ForeignKey(Menu, on_delete=models.CASCADE, related_name='repas')
    jour = models.PositiveSmallIntegerField(choices=JOURS)
    moment = models.ForeignKey(Moment, on_delete=models.CASCADE)
    recette = models.ForeignKey(Recette, on_delete=models.SET_NULL, null=True, blank=True)
    filtres = models.CharField(max_length=255, blank=True)

    class Meta:
        verbose_name_plural = 'repas'
        ordering = ['jour', 'moment__ordre']
        constraints = [
            models.UniqueConstraint(fields=['menu', 'jour', 'moment'], name='repas_unique_par_creneau'),
        ]

    def __str__(self):
        return f"{self.get_jour_display()} {self.moment} : {self.recette or '—'}"
