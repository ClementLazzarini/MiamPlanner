from itertools import groupby

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView, View

from .cuisine import cle_tri, rayon
from .forms import RecetteForm
from .models import Menu, Moment, Recette, Repas, Tag, lignes_propres

# --- Mixins ---


class StaffRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """
    Réserve la vue aux comptes « staff ».
    Visiteur non connecté -> page de connexion ; connecté sans droits -> 403.
    """

    def test_func(self):
        return self.request.user.is_staff  # type: ignore[union-attr]


# --- Vues CRUD : Recettes ---


class RecetteListView(StaffRequiredMixin, ListView):
    model = Recette
    context_object_name = 'recettes'

    def get_queryset(self):
        queryset = Recette.objects.prefetch_related('tags', 'moments')
        params = self.request.GET

        recherche = params.get('q', '').strip()
        if recherche:
            queryset = queryset.filter(Q(nom__icontains=recherche) | Q(ingredients__icontains=recherche))

        code_moment = params.get('moment', '')
        if code_moment:
            # Recettes proposables à ce moment : marquées pour lui, ou sans moment.
            queryset = queryset.filter(Q(moments__code=code_moment) | Q(moments__isnull=True))

        tag = params.get('tag', '')
        if tag.isdigit():
            queryset = queryset.filter(tags__pk=tag)

        return queryset.distinct()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        params = self.request.GET
        context.update({
            'moments': Moment.objects.all(),
            'tags': Tag.objects.all(),
            'q': params.get('q', '').strip(),
            'moment_actif': params.get('moment', ''),
            'tag_actif': params.get('tag', ''),
            'filtres_actifs': any(params.get(k) for k in ('q', 'moment', 'tag')),
            'total_recettes': Recette.objects.count(),
        })
        return context


class RecetteDetailView(StaffRequiredMixin, DetailView):
    model = Recette
    context_object_name = 'recette'

    def get_queryset(self):
        return Recette.objects.prefetch_related('tags', 'moments')


class RecetteEditeurMixin:
    """Partie commune création/modification : données de l'éditeur interactif."""

    model = Recette
    form_class = RecetteForm

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['donnees_editeur'] = {
            **context['form'].donnees_editeur(),
            'tous_les_tags': list(Tag.objects.values_list('nom', flat=True)),
        }
        context['suggestions_ingredients'] = suggestions_ingredients()
        return context

    def get_success_url(self):
        return reverse('recette_detail', kwargs={'pk': self.object.pk})


class RecetteCreateView(StaffRequiredMixin, SuccessMessageMixin, RecetteEditeurMixin, CreateView):
    success_message = "Recette « %(nom)s » ajoutée."

    def get_success_url(self):
        if '_continuer' in self.request.POST:
            return reverse('recette_creer')
        return super().get_success_url()


class RecetteUpdateView(StaffRequiredMixin, SuccessMessageMixin, RecetteEditeurMixin, UpdateView):
    success_message = "Recette « %(nom)s » enregistrée."


class RecetteDeleteView(StaffRequiredMixin, SuccessMessageMixin, DeleteView):
    model = Recette
    success_url = reverse_lazy('recette_list')

    def get_success_message(self, cleaned_data):
        return f"Recette « {self.object.nom} » supprimée."


# --- Utilitaires métier ---

TAGS_SAISON = ['Hiver', 'Printemps', 'Été', 'Automne']


def get_current_season() -> str:
    """Saison actuelle dans l'hémisphère nord."""
    month = timezone.localdate().month
    if month in (12, 1, 2):
        return 'Hiver'
    if month in (3, 4, 5):
        return 'Printemps'
    if month in (6, 7, 8):
        return 'Été'
    return 'Automne'


def get_random_recipe(tags=(), moment=None, exclure_ids=()) -> Recette | None:
    """
    Tire une recette au hasard.

    - `tags` : la recette doit avoir TOUS ces tags (insensible à la casse) ;
    - `moment` : la recette doit être prévue pour ce moment, ou n'avoir aucun moment ;
    - `exclure_ids` : recettes déjà tirées, évitées tant qu'il reste d'autres candidats.
    """
    queryset = Recette.objects.all()
    for tag_nom in tags:
        queryset = queryset.filter(tags__nom__iexact=tag_nom)
    if moment is not None:
        queryset = queryset.filter(Q(moments=moment) | Q(moments__isnull=True))
    queryset = queryset.distinct()

    if exclure_ids:
        recette = queryset.exclude(pk__in=exclure_ids).order_by('?').first()
        if recette:
            return recette
    return queryset.order_by('?').first()


def suggestions_ingredients(limite: int = 500) -> list[str]:
    """Ingrédients déjà saisis dans les recettes (sans doublon), pour l'autocomplétion."""
    vus = {}
    for texte in Recette.objects.exclude(ingredients='').values_list('ingredients', flat=True):
        for ligne in lignes_propres(texte):
            vus.setdefault(' '.join(ligne.lower().split()), ligne)
    return sorted(vus.values(), key=cle_tri)[:limite]


def construire_liste_courses(menu: Menu) -> tuple[list[dict], list[Recette]]:
    """
    Regroupe les ingrédients des recettes du menu.
    Les lignes identiques (casse et espaces ignorés) sont fusionnées avec un compteur,
    et chaque article est rangé dans son rayon du magasin.
    Renvoie (articles triés par rayon puis par produit, recettes du menu sans ingrédients).
    """
    articles: dict[str, dict] = {}
    sans_ingredients = []
    for repas in menu.repas.select_related('recette').exclude(recette=None):
        recette = repas.recette
        lignes = recette.liste_ingredients
        if not lignes and recette not in sans_ingredients:
            sans_ingredients.append(recette)
        for ligne in lignes:
            cle = ' '.join(ligne.lower().split())
            article = articles.setdefault(
                cle, {'cle': cle, 'texte': ligne, 'nb': 0, 'recettes': [], 'rayon': rayon(ligne)}
            )
            article['nb'] += 1
            if recette.nom not in article['recettes']:
                article['recettes'].append(recette.nom)
    tries = sorted(articles.values(), key=lambda a: (a['rayon']['ordre'], cle_tri(a['texte'])))
    return tries, sans_ingredients


# --- Générateur de menu ---


class GenerateurMenuView(StaffRequiredMixin, View):
    template_name = 'recettes/generateur.html'

    def get(self, request):
        moments = list(Moment.objects.all())
        jours = [
            {
                'numero': numero,
                'nom': nom,
                'creneaux': [
                    {'moment': moment, 'id': f"{nom.lower()}_{moment.code}"}
                    for moment in moments
                ],
            }
            for numero, nom in Repas.JOURS
        ]
        tags = list(Tag.objects.values_list('nom', flat=True))
        saison = get_current_season().lower()
        context = {
            'jours': jours,
            'moments': moments,
            'tous_les_tags': tags,
            'menu_existant': Menu.objects.exists(),
            'config_generateur': {
                'creneaux': [{'id': c['id'], 'moment': c['moment'].code} for j in jours for c in j['creneaux']],
                'tags': tags,
                'tags_saison': [tag.lower() for tag in TAGS_SAISON],
                # Tag de la saison en cours, pré-sélectionné dans chaque créneau s'il existe.
                'saison': next((tag for tag in tags if tag.lower() == saison), None),
            },
        }
        return render(request, self.template_name, context)

    def post(self, request):
        moments = list(Moment.objects.all())
        deja_tirees = set()
        repas_a_creer = []

        for numero, nom in Repas.JOURS:
            for moment in moments:
                creneau_id = f"{nom.lower()}_{moment.code}"
                if f'{creneau_id}_idee' not in request.POST:
                    continue
                tags = request.POST.getlist(f'{creneau_id}_tags')
                recette = get_random_recipe(tags=tags, moment=moment, exclure_ids=deja_tirees)
                if recette:
                    deja_tirees.add(recette.pk)
                repas_a_creer.append(
                    Repas(jour=numero, moment=moment, recette=recette, filtres=', '.join(tags)[:255])
                )

        if not repas_a_creer:
            messages.warning(request, "Active au moins un repas pour générer un menu.")
            return redirect('generateur')

        with transaction.atomic():
            Menu.objects.all().delete()
            menu = Menu.objects.create()
            for repas in repas_a_creer:
                repas.menu = menu
            Repas.objects.bulk_create(repas_a_creer)

        trouves = sum(1 for r in repas_a_creer if r.recette)
        message = f"Menu généré : {trouves} repas sur {len(repas_a_creer)}."
        if trouves < len(repas_a_creer):
            messages.warning(request, message + " Certains créneaux n'ont pas trouvé de recette.")
        else:
            messages.success(request, message)
        return redirect('mon_menu')


# --- Mon menu ---


class MonMenuView(StaffRequiredMixin, View):
    template_name = 'recettes/mon_menu.html'

    def get(self, request):
        menu = Menu.objects.first()
        jours = []
        if menu:
            recettes = list(Recette.objects.prefetch_related('moments'))
            repas_du_menu = menu.repas.select_related('moment', 'recette')
            for numero, groupe in groupby(repas_du_menu, key=lambda r: r.jour):
                liste = list(groupe)
                for repas in liste:
                    # Recettes proposées dans le sélecteur « Choisir » : d'abord celles adaptées au moment.
                    repas.choix_adaptes = [r for r in recettes if self._adaptee(r, repas.moment)]
                    repas.choix_autres = [r for r in recettes if not self._adaptee(r, repas.moment)]
                jours.append({
                    'numero': numero,
                    'nom': liste[0].get_jour_display(),
                    'repas': liste,
                    'nb_recettes': sum(1 for r in liste if r.recette),
                })
        aujourd_hui = timezone.localdate().weekday()
        context = {
            'menu': menu,
            'jours': jours,
            'aujourd_hui': aujourd_hui,
            'jour_du_jour': next((jour for jour in jours if jour['numero'] == aujourd_hui), None),
        }
        return render(request, self.template_name, context)

    @staticmethod
    def _adaptee(recette: Recette, moment: Moment) -> bool:
        moments = recette.moments.all()
        return not moments or moment in moments


class RepasModifierView(StaffRequiredMixin, View):
    """Actions sur un repas du menu : relancer le tirage, choisir une recette, retirer."""

    http_method_names = ['post']

    def post(self, request, pk):
        repas = get_object_or_404(Repas.objects.select_related('menu', 'moment', 'recette'), pk=pk)
        action = request.POST.get('action')
        libelle = f"{repas.get_jour_display()} {repas.moment.libelle.lower()}"
        ancre = f"#jour-{repas.jour}"

        if action == 'relancer':
            tags = [t.strip() for t in repas.filtres.split(',') if t.strip()]
            deja_prevues = set(repas.menu.repas.exclude(recette=None).values_list('recette_id', flat=True))
            nouvelle = get_random_recipe(tags=tags, moment=repas.moment, exclure_ids=deja_prevues)
            if nouvelle and nouvelle.pk != repas.recette_id:
                repas.recette = nouvelle
                repas.save(update_fields=['recette'])
                messages.success(request, f"{libelle} : {nouvelle.nom}.")
            else:
                messages.info(request, f"{libelle} : aucune autre recette ne correspond.")

        elif action == 'choisir':
            recette_id = request.POST.get('recette', '')
            recette = get_object_or_404(Recette, pk=int(recette_id) if recette_id.isdigit() else 0)
            repas.recette = recette
            repas.save(update_fields=['recette'])
            messages.success(request, f"{libelle} : {recette.nom}.")

        elif action == 'retirer':
            repas.delete()
            messages.success(request, f"{libelle} retiré du menu.")
            ancre = ''

        return redirect(reverse('mon_menu') + ancre)


class MenuEffacerView(StaffRequiredMixin, View):
    http_method_names = ['post']

    def post(self, request):
        Menu.objects.all().delete()
        messages.success(request, "Menu effacé.")
        return redirect('mon_menu')


class ListeCoursesView(StaffRequiredMixin, View):
    template_name = 'recettes/liste_courses.html'

    def get(self, request):
        menu = Menu.objects.first()
        articles, sans_ingredients = construire_liste_courses(menu) if menu else ([], [])
        context = {
            'menu': menu,
            'articles': articles,
            'sans_ingredients': sans_ingredients,
        }
        return render(request, self.template_name, context)
