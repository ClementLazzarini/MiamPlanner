from django import forms

from .models import Recette, Tag, lignes_propres


class TagsField(forms.Field):
    """Liste de noms de tags libres (envoyés en champs cachés `tags_noms`), sans doublon."""

    widget = forms.MultipleHiddenInput

    def to_python(self, value):
        noms = []
        for nom in value or []:
            nom = ' '.join(str(nom).replace(',', ' ').split())[:100]
            if nom and nom.lower() not in (n.lower() for n in noms):
                noms.append(nom)
        return noms


class RecetteForm(forms.ModelForm):
    """
    Formulaire de recette piloté par l'éditeur interactif (static/js/recette_form.js).
    Les ingrédients et les étapes arrivent en texte, une ligne par élément ;
    les tags arrivent par leur nom et sont créés s'ils n'existent pas.
    """

    tags_noms = TagsField(required=False)

    class Meta:
        model = Recette
        fields = ['nom', 'temps_preparation', 'temps_cuisson', 'ingredients', 'etapes', 'moments', 'lien_source']
        widgets = {
            'ingredients': forms.HiddenInput,
            'etapes': forms.HiddenInput,
            'moments': forms.CheckboxSelectMultiple,
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk and not self.is_bound:
            self.initial['tags_noms'] = [tag.nom for tag in self.instance.tags.all()]

    def clean_ingredients(self):
        return '\n'.join(lignes_propres(self.cleaned_data['ingredients']))

    def clean_etapes(self):
        return '\n'.join(lignes_propres(self.cleaned_data['etapes']))

    def donnees_editeur(self) -> dict:
        """État initial de l'éditeur : valeurs envoyées (si erreur) ou valeurs de la recette."""

        def nombre(champ):
            valeur = self[champ].value()
            return int(valeur) if str(valeur).isdigit() else 0

        return {
            'nom': self['nom'].value() or '',
            'temps_preparation': nombre('temps_preparation'),
            'temps_cuisson': nombre('temps_cuisson'),
            'ingredients': lignes_propres(self['ingredients'].value() or ''),
            'etapes': lignes_propres(self['etapes'].value() or ''),
            'tags': self.fields['tags_noms'].to_python(self['tags_noms'].value()),
            'lien_source': self['lien_source'].value() or '',
        }

    def save(self, commit=True):
        recette = super().save(commit=commit)
        if commit:
            self._enregistrer_tags(recette)
        else:
            save_m2m = self.save_m2m

            def save_m2m_et_tags():
                save_m2m()
                self._enregistrer_tags(recette)

            self.save_m2m = save_m2m_et_tags
        return recette

    def _enregistrer_tags(self, recette):
        tags = []
        for nom in self.cleaned_data.get('tags_noms', []):
            tags.append(Tag.objects.filter(nom__iexact=nom).first() or Tag.objects.create(nom=nom))
        recette.tags.set(tags)
