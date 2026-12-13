from datetime import datetime
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Menu, Moment, Recette, Repas, Tag, lignes_propres
from .views import construire_liste_courses, get_current_season, get_random_recipe

User = get_user_model()


class BaseTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff = User.objects.create_user('chef', password='motdepasse-test', is_staff=True)
        cls.simple = User.objects.create_user('visiteur', password='motdepasse-test')
        # Les 4 moments sont créés par la migration 0004.
        cls.matin = Moment.objects.get(code='matin')
        cls.midi = Moment.objects.get(code='midi')
        cls.soir = Moment.objects.get(code='soir')

    def login_staff(self):
        self.client.force_login(self.staff)


class AccesTests(BaseTestCase):
    URLS = ['recette_list', 'recette_creer', 'generateur', 'mon_menu']

    def test_anonyme_redirige_vers_connexion(self):
        for name in self.URLS:
            with self.subTest(name=name):
                url = reverse(name)
                response = self.client.get(url)
                self.assertRedirects(response, f"{reverse('login')}?next={url}", fetch_redirect_response=False)

    def test_utilisateur_non_staff_interdit(self):
        self.client.force_login(self.simple)
        for name in self.URLS:
            with self.subTest(name=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 403)

    def test_staff_autorise(self):
        self.login_staff()
        for name in self.URLS:
            with self.subTest(name=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 200)

    def test_page_connexion_et_deconnexion(self):
        self.assertEqual(self.client.get(reverse('login')).status_code, 200)
        response = self.client.post(reverse('login'), {'username': 'chef', 'password': 'motdepasse-test'})
        self.assertRedirects(response, reverse('recette_list'))
        response = self.client.post(reverse('logout'))
        self.assertRedirects(response, reverse('login'))
        self.assertEqual(self.client.get(reverse('recette_list')).status_code, 302)

    def test_robots_txt_interdit_tout(self):
        response = self.client.get('/robots.txt')
        self.assertContains(response, 'Disallow: /')


class RecetteCrudTests(BaseTestCase):
    def setUp(self):
        self.login_staff()

    def test_creation_avec_moments(self):
        response = self.client.post(reverse('recette_creer'), {
            'nom': 'Porridge',
            'temps_preparation': 5,
            'temps_cuisson': 5,
            'ingredients': "Flocons d'avoine\nLait",
            'etapes': 'Cuire.',
            'moments': [self.matin.pk],
            'lien_source': '',
        })
        recette = Recette.objects.get(nom='Porridge')
        self.assertRedirects(response, reverse('recette_detail', args=[recette.pk]))
        self.assertQuerySetEqual(recette.moments.all(), [self.matin])

    def test_temps_negatif_refuse(self):
        response = self.client.post(reverse('recette_creer'), {
            'nom': 'Erreur', 'temps_preparation': -1, 'temps_cuisson': 0,
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Recette.objects.filter(nom='Erreur').exists())

    def test_modification_et_suppression(self):
        recette = Recette.objects.create(nom='Soupe')
        response = self.client.post(reverse('recette_modifier', args=[recette.pk]), {
            'nom': 'Soupe de légumes', 'temps_preparation': 10, 'temps_cuisson': 20,
        })
        self.assertRedirects(response, reverse('recette_detail', args=[recette.pk]))
        recette.refresh_from_db()
        self.assertEqual(recette.nom, 'Soupe de légumes')

        response = self.client.post(reverse('recette_supprimer', args=[recette.pk]))
        self.assertRedirects(response, reverse('recette_list'))
        self.assertFalse(Recette.objects.filter(pk=recette.pk).exists())

    def test_nom_echappe_dans_les_pages(self):
        recette = Recette.objects.create(nom='<img src=x onerror=alert(1)>')
        for url in (reverse('recette_list'), reverse('recette_detail', args=[recette.pk])):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertNotContains(response, '<img src=x')
                self.assertContains(response, '&lt;img src=x')


class SaisonTests(TestCase):
    def test_saisons(self):
        attendus = {1: 'Hiver', 4: 'Printemps', 7: 'Été', 10: 'Automne', 12: 'Hiver'}
        for mois, saison in attendus.items():
            with self.subTest(mois=mois):
                date = timezone.make_aware(datetime(2026, mois, 15, 12))
                with mock.patch('recettes.views.timezone.localdate', return_value=date.date()):
                    self.assertEqual(get_current_season(), saison)


class TirageTests(BaseTestCase):
    def test_filtre_par_tags(self):
        rapide = Tag.objects.create(nom='Rapide')
        bonne = Recette.objects.create(nom='Salade')
        bonne.tags.add(rapide)
        Recette.objects.create(nom='Pot-au-feu')
        for _ in range(10):
            self.assertEqual(get_random_recipe(tags=['rapide']), bonne)
        self.assertIsNone(get_random_recipe(tags=['inexistant']))

    def test_filtre_par_moment(self):
        porridge = Recette.objects.create(nom='Porridge')
        porridge.moments.add(self.matin)
        universelle = Recette.objects.create(nom='Omelette')  # aucun moment = partout
        for _ in range(10):
            self.assertEqual(get_random_recipe(moment=self.soir), universelle)
            self.assertIn(get_random_recipe(moment=self.matin), {porridge, universelle})

    def test_exclusion_puis_repli(self):
        a = Recette.objects.create(nom='A')
        b = Recette.objects.create(nom='B')
        for _ in range(10):
            self.assertEqual(get_random_recipe(exclure_ids={a.pk}), b)
        # Plus aucun candidat hors exclusion : on accepte un doublon plutôt qu'un créneau vide.
        self.assertIn(get_random_recipe(exclure_ids={a.pk, b.pk}), {a, b})


class GenerateurTests(BaseTestCase):
    def setUp(self):
        self.login_staff()

    def test_formulaire_affiche_les_moments(self):
        response = self.client.get(reverse('generateur'))
        for nom in ('lundi_matin_idee', 'lundi_gouter_idee', 'dimanche_soir_idee'):
            self.assertContains(response, f'name="{nom}"')
        self.assertContains(response, 'Goûter')

    def test_generation_enregistre_le_menu_sans_doublon(self):
        recettes = [Recette.objects.create(nom=f'Plat {i}') for i in range(3)]
        response = self.client.post(reverse('generateur'), {
            'lundi_midi_idee': 'on',
            'lundi_soir_idee': 'on',
            'mardi_midi_idee': 'on',
        })
        self.assertRedirects(response, reverse('mon_menu'))

        menu = Menu.objects.get()
        repas = list(menu.repas.all())
        self.assertEqual(len(repas), 3)
        self.assertEqual(len({r.recette_id for r in repas}), 3)
        self.assertTrue(all(r.recette in recettes for r in repas))

        page = self.client.get(reverse('mon_menu'))
        self.assertContains(page, 'Lundi')
        self.assertContains(page, 'Mardi')
        self.assertNotContains(page, 'Mercredi')

    def test_creneau_sans_recette_et_filtres_conserves(self):
        Recette.objects.create(nom='Plat')
        self.client.post(reverse('generateur'), {
            'lundi_midi_idee': 'on',
            'lundi_midi_tags': ['Introuvable'],
        })
        repas = Repas.objects.get()
        self.assertIsNone(repas.recette)
        self.assertEqual(repas.filtres, 'Introuvable')
        self.assertContains(self.client.get(reverse('mon_menu')), 'Aucune recette trouvée (tags : Introuvable)')

    def test_nouvelle_generation_remplace_l_ancien_menu(self):
        Recette.objects.create(nom='Plat')
        self.client.post(reverse('generateur'), {'lundi_midi_idee': 'on'})
        self.client.post(reverse('generateur'), {'mardi_soir_idee': 'on'})
        self.assertEqual(Menu.objects.count(), 1)
        repas = Repas.objects.get()
        self.assertEqual((repas.jour, repas.moment), (1, self.soir))

    def test_effacer_le_menu(self):
        Menu.objects.create()
        self.assertEqual(self.client.get(reverse('menu_effacer')).status_code, 405)
        response = self.client.post(reverse('menu_effacer'))
        self.assertRedirects(response, reverse('mon_menu'))
        self.assertFalse(Menu.objects.exists())
        self.assertContains(self.client.get(reverse('mon_menu')), 'Ton menu est vide')


class RecetteFonctionnalitesTests(BaseTestCase):
    def setUp(self):
        self.login_staff()

    def test_lignes_propres(self):
        texte = "- 3 pommes\n\n• sel\n3-4 carottes\n2.5 kg farine\n1. Préchauffer\n2) Mélanger\n"
        self.assertEqual(
            lignes_propres(texte),
            ['3 pommes', 'sel', '3-4 carottes', '2.5 kg farine', 'Préchauffer', 'Mélanger'],
        )

    def test_tags_par_nom_crees_et_reutilises(self):
        Tag.objects.create(nom='Rapide')
        response = self.client.post(reverse('recette_creer'), {
            'nom': 'Wrap', 'temps_preparation': 5, 'temps_cuisson': 0,
            'tags_noms': ['rapide', ' Végé ', 'végé', ''],
        }, follow=True)
        recette = Recette.objects.get(nom='Wrap')
        self.assertEqual(sorted(t.nom for t in recette.tags.all()), ['Rapide', 'Végé'])
        self.assertEqual(Tag.objects.count(), 2)
        self.assertContains(response, 'Recette « Wrap » ajoutée.')

    def test_modification_retire_les_tags_absents(self):
        recette = Recette.objects.create(nom='Soupe')
        recette.tags.add(Tag.objects.create(nom='Hiver'), Tag.objects.create(nom='Rapide'))
        page = self.client.get(reverse('recette_modifier', args=[recette.pk]))
        self.assertEqual(sorted(page.context['donnees_editeur']['tags']), ['Hiver', 'Rapide'])

        self.client.post(reverse('recette_modifier', args=[recette.pk]), {
            'nom': 'Soupe', 'temps_preparation': 0, 'temps_cuisson': 0, 'tags_noms': ['Hiver'],
        })
        self.assertEqual([t.nom for t in recette.tags.all()], ['Hiver'])

    def test_ingredients_et_etapes_nettoyes(self):
        self.client.post(reverse('recette_creer'), {
            'nom': 'Crêpes', 'temps_preparation': 0, 'temps_cuisson': 0,
            'ingredients': '- 250 g de farine\n\n•  4 oeufs ',
            'etapes': '1. Mélanger\n2) Cuire',
        })
        recette = Recette.objects.get(nom='Crêpes')
        self.assertEqual(recette.ingredients, '250 g de farine\n4 oeufs')
        self.assertEqual(recette.etapes, 'Mélanger\nCuire')

    def test_enregistrer_et_continuer(self):
        response = self.client.post(reverse('recette_creer'), {
            'nom': 'Salade', 'temps_preparation': 0, 'temps_cuisson': 0, '_continuer': '1',
        })
        self.assertRedirects(response, reverse('recette_creer'))

    def test_erreur_conserve_la_saisie(self):
        response = self.client.post(reverse('recette_creer'), {
            'nom': '', 'temps_preparation': 5, 'temps_cuisson': 0,
            'ingredients': 'Farine\nLait', 'tags_noms': ['Nouveau'],
        })
        self.assertEqual(response.status_code, 200)
        donnees = response.context['donnees_editeur']
        self.assertEqual(donnees['ingredients'], ['Farine', 'Lait'])
        self.assertEqual(donnees['tags'], ['Nouveau'])
        self.assertEqual(donnees['temps_preparation'], 5)
        self.assertFalse(Tag.objects.filter(nom='Nouveau').exists())

    def test_suggestions_ingredients(self):
        Recette.objects.create(nom='A', ingredients='250 g de farine\nSel')
        Recette.objects.create(nom='B', ingredients='sel\nBeurre')
        page = self.client.get(reverse('recette_creer'))
        self.assertEqual(page.context['suggestions_ingredients'], ['Beurre', '250 g de farine', 'Sel'])
        self.assertContains(page, '<option value="250 g de farine">')

    def test_recherche_et_filtres(self):
        rapide = Tag.objects.create(nom='Rapide')
        porridge = Recette.objects.create(nom='Porridge', ingredients="Flocons d'avoine\nLait")
        porridge.moments.add(self.matin)
        gratin = Recette.objects.create(nom='Gratin', ingredients='Pommes de terre\nLait')
        gratin.moments.add(self.soir)
        gratin.tags.add(rapide)
        omelette = Recette.objects.create(nom='Omelette', ingredients='Oeufs')  # aucun moment

        def noms(**params):
            response = self.client.get(reverse('recette_list'), params)
            return sorted(r.nom for r in response.context['recettes'])

        self.assertEqual(noms(q='gratin'), ['Gratin'])
        self.assertEqual(noms(q='lait'), ['Gratin', 'Porridge'])
        self.assertEqual(noms(moment='matin'), ['Omelette', 'Porridge'])
        self.assertEqual(noms(tag=rapide.pk), ['Gratin'])
        self.assertEqual(noms(q='lait', moment='soir'), ['Gratin'])
        self.assertEqual(noms(), ['Gratin', 'Omelette', 'Porridge'])
        self.assertContains(self.client.get(reverse('recette_list'), {'q': 'zzz'}), 'Aucune recette ne correspond')

    def test_detail_en_listes(self):
        recette = Recette.objects.create(nom='Crêpes', ingredients='- Farine\n- Lait', etapes='1. Mélanger\n2. Cuire')
        response = self.client.get(reverse('recette_detail', args=[recette.pk]))
        self.assertContains(response, '<span>Farine</span>', html=False)
        self.assertContains(response, 'Mélanger')
        self.assertNotContains(response, '1. Mélanger')


class MenuActionsTests(BaseTestCase):
    def setUp(self):
        self.login_staff()
        self.a = Recette.objects.create(nom='A', ingredients='2 oeufs\nSel')
        self.b = Recette.objects.create(nom='B', ingredients='sel\nBeurre')
        self.menu = Menu.objects.create()
        self.repas = Repas.objects.create(menu=self.menu, jour=0, moment=self.midi, recette=self.a)

    def url(self):
        return reverse('repas_modifier', args=[self.repas.pk])

    def test_generation_sans_creneau_conserve_le_menu(self):
        response = self.client.post(reverse('generateur'), {})
        self.assertRedirects(response, reverse('generateur'))
        self.assertTrue(Menu.objects.filter(pk=self.menu.pk).exists())

    def test_relancer_change_de_recette(self):
        response = self.client.post(self.url(), {'action': 'relancer'})
        self.assertRedirects(response, reverse('mon_menu') + '#jour-0', fetch_redirect_response=False)
        self.repas.refresh_from_db()
        self.assertEqual(self.repas.recette, self.b)

    def test_relancer_sans_alternative(self):
        self.b.delete()
        response = self.client.post(self.url(), {'action': 'relancer'}, follow=True)
        self.repas.refresh_from_db()
        self.assertEqual(self.repas.recette, self.a)
        self.assertContains(response, 'aucune autre recette ne correspond')

    def test_choisir_une_recette(self):
        self.client.post(self.url(), {'action': 'choisir', 'recette': self.b.pk})
        self.repas.refresh_from_db()
        self.assertEqual(self.repas.recette, self.b)
        self.assertEqual(self.client.post(self.url(), {'action': 'choisir', 'recette': 'abc'}).status_code, 404)
        self.assertEqual(self.client.get(self.url()).status_code, 405)

    def test_retirer_un_repas(self):
        self.client.post(self.url(), {'action': 'retirer'})
        self.assertFalse(Repas.objects.exists())

    def test_mon_menu_affiche_le_selecteur(self):
        response = self.client.get(reverse('mon_menu'))
        self.assertContains(response, 'Adaptées au midi')
        self.assertContains(response, f'id="jour-0"')

    def test_liste_de_courses(self):
        Repas.objects.create(menu=self.menu, jour=1, moment=self.soir, recette=self.b)
        Repas.objects.create(menu=self.menu, jour=2, moment=self.soir, recette=Recette.objects.create(nom='Vide'))
        articles, sans_ingredients = construire_liste_courses(self.menu)
        self.assertEqual([a['texte'] for a in articles], ['Beurre', '2 oeufs', 'Sel'])
        sel = articles[2]
        self.assertEqual((sel['nb'], sel['recettes']), (2, ['A', 'B']))
        self.assertEqual([r.nom for r in sans_ingredients], ['Vide'])

        response = self.client.get(reverse('liste_courses'))
        self.assertContains(response, '×2')
        self.assertContains(response, 'Vide')

    def test_liste_de_courses_sans_menu(self):
        Menu.objects.all().delete()
        self.assertContains(self.client.get(reverse('liste_courses')), 'abord ton menu de la semaine')


class CuisineTests(TestCase):
    def test_illustration_d_apres_le_nom(self):
        from .cuisine import illustration
        self.assertEqual(illustration('Gratin dauphinois')['emoji'], '🥔')
        self.assertEqual(illustration('Pain au chocolat')['emoji'], '🥐')  # expression la plus longue
        self.assertEqual(illustration('Riz au lait')['emoji'], '🍮')
        self.assertEqual(illustration('Banana bread 🍰')['emoji'], '🍰')  # émoji du nom prioritaire
        self.assertEqual(illustration('Truc mystère'), {'emoji': '🍽️', 'teinte': 'bg-creme-200'})

    def test_rayons(self):
        from .cuisine import rayon
        cas = {
            '3 bananes bien mûres': 'fruits-legumes',
            '1 kg de pommes de terre': 'fruits-legumes',
            "2 gousses d'ail": 'fruits-legumes',
            '50 cl de lait': 'cremerie',
            '400 ml de lait de coco': 'epicerie',
            '3 œufs': 'cremerie',
            '1 pâte feuilletée': 'cremerie',
            '500 g de pâtes': 'epicerie',
            '1 boîte de thon': 'epicerie',
            '200 g de saumon': 'boucherie',
            '200 g de petits pois surgelés': 'surgeles',
            'Truc bizarre': 'autres',
        }
        for ingredient, code in cas.items():
            with self.subTest(ingredient=ingredient):
                self.assertEqual(rayon(ingredient)['code'], code)

    def test_filtre_duree(self):
        from .templatetags.miam import duree
        self.assertEqual([duree(0), duree(45), duree(60), duree(75), duree(None)], ['0 min', '45 min', '1 h', '1 h 15', '0 min'])

    def test_liste_de_courses_par_rayon(self):
        menu = Menu.objects.create()
        recette = Recette.objects.create(nom='Crêpes', ingredients='Sel\n2 oeufs\n250 g de farine\n3 bananes')
        Repas.objects.create(menu=menu, jour=0, moment=Moment.objects.get(code='matin'), recette=recette)
        articles, _ = construire_liste_courses(menu)
        self.assertEqual(
            [(a['rayon']['nom'], a['texte']) for a in articles],
            [('Fruits & légumes', '3 bananes'), ('Crèmerie & frais', '2 oeufs'),
             ('Épicerie', '250 g de farine'), ('Épicerie', 'Sel')],
        )
