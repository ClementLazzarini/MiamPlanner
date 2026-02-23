from django import forms
from .models import Recette

class RecetteForm(forms.ModelForm):
    class Meta:
        model = Recette
        # On dit au formulaire quels champs on veut
        fields = ['nom', 'temps_preparation', 'temps_cuisson', 'ingredients', 'etapes', 'tags', 'lien_source']

        input_classes = 'w-full bg-white border border-gray-300 text-gray-900 rounded-lg focus:ring-indigo-500 focus:border-indigo-500 block p-2.5 shadow-sm transition-colors'

        # Ceci les transforme en jolies cases à cocher.
        widgets = {
            'nom': forms.TextInput(attrs={
                'class': input_classes, 
                'placeholder': 'Ex: Tarte aux pommes'
            }),
            'temps_preparation': forms.NumberInput(attrs={
                'class': input_classes
            }),
            'temps_cuisson': forms.NumberInput(attrs={
                'class': input_classes
            }),
            'ingredients': forms.Textarea(attrs={
                'class': input_classes, 
                'rows': 4,
                'placeholder': '- 3 pommes\n- 1 pâte brisée...'
            }),
            'etapes': forms.Textarea(attrs={
                'class': input_classes, 
                'rows': 4
            }),
            'lien_source': forms.URLInput(attrs={
                'class': input_classes,
                'placeholder': 'https://...'
            }),
            
            'tags': forms.CheckboxSelectMultiple,
        }