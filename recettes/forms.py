from django import forms

from .models import Recette, Tag

INPUT_CLASSES = (
    'w-full bg-white border border-gray-300 text-gray-900 rounded-lg '
    'focus:ring-indigo-500 focus:border-indigo-500 block p-2.5 shadow-sm transition-colors'
)


class RecetteForm(forms.ModelForm):
    nouveaux_tags = forms.CharField(
        label='Nouveaux tags',
        required=False,
        max_length=500,
        help_text='Séparés par des virgules, ex : Rapide, Végé',
        widget=forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Rapide, Végé...'}),
    )

    class Meta:
        model = Recette
        fields = ['nom', 'temps_preparation', 'temps_cuisson', 'ingredients', 'etapes', 'moments', 'tags', 'lien_source']
        widgets = {
            'nom': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Ex : Tarte aux pommes'}),
            'temps_preparation': forms.NumberInput(attrs={'class': INPUT_CLASSES, 'min': 0}),
            'temps_cuisson': forms.NumberInput(attrs={'class': INPUT_CLASSES, 'min': 0}),
            'ingredients': forms.Textarea(attrs={
                'class': INPUT_CLASSES,
                'rows': 5,
                'placeholder': '3 pommes\n1 pâte brisée\n50 g de beurre',
            }),
            'etapes': forms.Textarea(attrs={
                'class': INPUT_CLASSES,
                'rows': 5,
                'placeholder': 'Une étape par ligne',
            }),
            'lien_source': forms.URLInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'https://...'}),
            'moments': forms.CheckboxSelectMultiple,
            'tags': forms.CheckboxSelectMultiple,
        }

    def clean_nouveaux_tags(self) -> list[str]:
        noms = []
        for nom in self.cleaned_data['nouveaux_tags'].split(','):
            nom = ' '.join(nom.split())[:100]
            if nom and nom.lower() not in (n.lower() for n in noms):
                noms.append(nom)
        return noms

    def save(self, commit=True):
        recette = super().save(commit=commit)
        if commit:
            self._ajouter_nouveaux_tags(recette)
        else:
            save_m2m = self.save_m2m

            def save_m2m_et_tags():
                save_m2m()
                self._ajouter_nouveaux_tags(recette)

            self.save_m2m = save_m2m_et_tags
        return recette

    def _ajouter_nouveaux_tags(self, recette):
        for nom in self.cleaned_data.get('nouveaux_tags', []):
            tag = Tag.objects.filter(nom__iexact=nom).first() or Tag.objects.create(nom=nom)
            recette.tags.add(tag)
