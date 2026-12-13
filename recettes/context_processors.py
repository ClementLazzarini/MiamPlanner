_SECTIONS = {
    'recette_list': 'recettes',
    'recette_detail': 'recettes',
    'recette_modifier': 'recettes',
    'recette_supprimer': 'recettes',
    'recette_creer': 'creer',
    'mon_menu': 'menu',
    'liste_courses': 'courses',
    'generateur': 'generateur',
}


def navigation(request):
    """Rubrique active de la navigation (barre du haut et barre du bas)."""
    url_name = getattr(request.resolver_match, 'url_name', None)
    return {'section': _SECTIONS.get(url_name, '')}
