from django.contrib.auth.mixins import UserPassesTestMixin
from django.contrib.admin.views.decorators import staff_member_required
from django.urls import reverse_lazy, reverse
from django.utils import timezone
from django.shortcuts import render
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView, View

from .models import Recette, Tag
from .forms import RecetteForm

# --- Mixins ---

class StaffRequiredMixin(UserPassesTestMixin):
    """
    Mixin réutilisable pour restreindre l'accès aux vues basées sur les classes (CBV).
    Remplace l'utilisation répétitive du décorateur @method_decorator.
    """
    def test_func(self):
        return self.request.user.is_staff # type: ignore

# --- Vues CRUD : Recettes ---

class RecetteListView(StaffRequiredMixin, ListView):
    """Affiche la liste complète des recettes."""
    model = Recette
    context_object_name = 'recettes'

class RecetteDetailView(StaffRequiredMixin, DetailView):
    """Affiche les détails d'une recette spécifique."""
    model = Recette
    context_object_name = 'recette'

class RecetteCreateView(StaffRequiredMixin, CreateView):
    """Gère la création d'une nouvelle recette via un formulaire."""
    model = Recette
    form_class = RecetteForm
    template_name = 'recettes/recette_form.html'
    success_url = reverse_lazy('recette_list')

class RecetteUpdateView(StaffRequiredMixin, UpdateView):
    """Gère la modification d'une recette existante."""
    model = Recette
    form_class = RecetteForm
    template_name = 'recettes/recette_form.html'
    success_url = reverse_lazy('recette_list')

class RecetteDeleteView(StaffRequiredMixin, DeleteView):
    """Gère la suppression d'une recette avec page de confirmation."""
    model = Recette
    template_name = 'recettes/recette_confirm_delete.html'
    success_url = reverse_lazy('recette_list')

# --- Utilitaires Métier ---

def get_current_season() -> str:
    """Détermine la saison actuelle dans l'hémisphère nord."""
    month = timezone.now().month
    
    if month in (12, 1, 2):
        return 'Hiver'
    elif month in (3, 4, 5):
        return 'Printemps'
    elif month in (6, 7, 8):
        return 'Été'
    return 'Automne'

def get_random_recipe(criteres: dict) -> Recette | None:
    """
    Retourne une recette aléatoire correspondant aux critères fournis.
    
    Args:
        criteres (dict): Dictionnaire de filtres (ex: {'tags': ['rapide', 'été']}).
    """
    queryset = Recette.objects.all()
    tags = criteres.get('tags', [])
    
    # Application des filtres de tags (intersection inclusive)
    for tag_nom in tags:
        queryset = queryset.filter(tags__nom__iexact=tag_nom)

    return queryset.order_by('?').distinct().first()

# --- Générateur de Menu ---

class GenerateurMenuView(StaffRequiredMixin, View):
    """Vue gérant l'interface de génération de menus aléatoires."""
    template_name = 'recettes/generateur.html'
    
    JOURS_LISTE = ['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi', 'Dimanche']
    REPAS_LISTE = ['Midi', 'Soir']
    TAGS_SAISON = ['Hiver', 'Printemps', 'Été', 'Automne']

    def get_common_context(self) -> dict:
        """Centralise le contexte partagé entre GET et POST pour éviter la duplication de code."""
        return {
            'tous_les_tags': Tag.objects.all(),
            'jours_liste': self.JOURS_LISTE,
            'repas_liste': self.REPAS_LISTE, 
            'tags_saison_lower': [tag.lower() for tag in self.TAGS_SAISON],
            'saison_actuelle_lower': get_current_season().lower(),
        }

    def get(self, request):
        """Affiche le formulaire vierge du générateur."""
        return render(request, self.template_name, self.get_common_context())
    
    def post(self, request):
        """Traite les critères envoyés et génère le menu correspondant."""
        menu_genere = {}
        menu_simple_json = {}

        for jour in self.JOURS_LISTE:
            for repas in self.REPAS_LISTE:
                repas_id = f"{jour.lower()}_{repas.lower()}"
                nom_propre = f"{jour} {repas}"

                if f'{repas_id}_idee' in request.POST:
                    tags_coches = request.POST.getlist(f'{repas_id}_tags')
                    criteres = {'tags': tags_coches} if tags_coches else {}
                    
                    recette = get_random_recipe(criteres)
                    
                    menu_genere[nom_propre] = {
                        'recette': recette,
                        'tags_filtres': tags_coches
                    }
                    
                    if recette:
                        menu_simple_json[nom_propre] = {
                            'nom': recette.nom,
                            'url': reverse('recette_detail', kwargs={'pk': recette.pk})
                        }
                    else:
                        menu_simple_json[nom_propre] = {
                            'nom': f"(Aucune recette trouvée - Tags: {', '.join(tags_coches)})",
                            'url': None
                        }
                else:
                    menu_simple_json[nom_propre] = None

        contexte = self.get_common_context()
        contexte.update({
            'menu_genere': menu_genere,
            'menu_simple_json': menu_simple_json
        })
        
        return render(request, self.template_name, contexte)

# --- Vues annexes ---

@staff_member_required
def mon_menu_view(request):
    """Affiche la page lisant le menu enregistré côté client (localStorage)."""
    return render(request, 'recettes/mon_menu.html')