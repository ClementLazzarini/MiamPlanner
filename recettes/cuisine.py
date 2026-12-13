"""
Connaissances culinaires de l'app : quantités, illustrations des recettes,
rayons du magasin pour la liste de courses et apparence des moments du repas.

Les classes Tailwind sont écrites en entier ici : Tailwind analyse ce fichier
pour savoir quelles classes générer.
"""

import re
import unicodedata

# --- Texte ---


def sans_accents(texte: str) -> str:
    """Minuscules, sans accents ni ligatures : « Œufs brouillés » -> « oeufs brouilles »."""
    texte = (texte or '').lower().replace('œ', 'oe').replace('æ', 'ae')
    return unicodedata.normalize('NFKD', texte).encode('ascii', 'ignore').decode()


def _mots(texte: str) -> list[str]:
    """Mots normalisés pour la reconnaissance, au singulier approximatif (« tomates » -> « tomate »)."""
    mots = re.findall(r'[a-z]+', sans_accents(texte))
    return [mot[:-1] if len(mot) > 3 and mot[-1] in 'sx' else mot for mot in mots]


class _Lexique:
    """
    Associe des expressions d'un ou plusieurs mots à une valeur.
    Dans un texte, l'expression qui apparaît en premier l'emporte ; à position égale, la plus longue
    (« lait de coco » avant « lait », « pomme de terre » avant « pomme »).
    """

    def __init__(self, entrees):
        self._expressions: dict[tuple[str, ...], object] = {}
        for valeur, expressions in entrees:
            for expression in expressions.split(','):
                mots = tuple(_mots(expression))
                if mots:
                    self._expressions.setdefault(mots, valeur)
        self._longueur_max = max(len(mots) for mots in self._expressions)

    def chercher(self, texte: str):
        mots = _mots(texte)
        for debut in range(len(mots)):
            for longueur in range(min(self._longueur_max, len(mots) - debut), 0, -1):
                valeur = self._expressions.get(tuple(mots[debut:debut + longueur]))
                if valeur is not None:
                    return valeur
        return None


# --- Quantités ---

# Quantité + unité éventuelle + « de » en tête d'ingrédient : "250 g de ", "1 kg ", "2 c. à soupe d'"...
_QUANTITE_UNITE = re.compile(
    r"^[\d\s.,/½¼¾x×-]+"
    r"(?:(?:kg|g|mg|cl|ml|dl|litres?|l|c\.?\s*à\s*(?:soupe|café|s|c)\.?|cs|cc|pincées?|tranches?|sachets?|boîtes?"
    r"|gousses?|brins?|feuilles?|verres?|tasses?|bottes?|poignées?)(?![a-zà-ÿ])\.?\s*)?"
    r"(?:de\s+|d['’]\s*)?",
    re.IGNORECASE,
)


def produit(ingredient: str) -> str:
    """L'ingrédient sans sa quantité : « 250 g de farine » -> « farine »."""
    return _QUANTITE_UNITE.sub('', ingredient) or ingredient


def cle_tri(ingredient: str) -> str:
    """Clé de tri d'un ingrédient : le produit, sans accents, en minuscules."""
    return sans_accents(produit(ingredient))


# --- Illustration d'une recette ---

_SUCRE = 'bg-rose-100'
_VERT = 'bg-basilic-100'
_PLAT = 'bg-tomate-100'
_MER = 'bg-sky-100'
_MATIN = 'bg-moutarde-100'
_NEUTRE = 'bg-creme-200'

_ILLUSTRATIONS = _Lexique([
    (('🥞', _SUCRE), "crêpe, pancake, blini, galette"),
    (('🧇', _SUCRE), "gaufre, waffle"),
    (('🍰', _SUCRE), "gâteau, cake, fondant, cheesecake, tiramisu, moelleux, charlotte, fraisier, bûche, quatre-quarts"),
    (('🍫', _SUCRE), "chocolat, brownie, mousse au chocolat"),
    (('🍪', _SUCRE), "cookie, biscuit, sablé, palet"),
    (('🧁', _SUCRE), "muffin, cupcake, madeleine, financier"),
    (('🥧', _SUCRE), "tarte, crumble, clafoutis"),
    (('🍮', _SUCRE), "flan, crème brûlée, crème dessert, panna cotta, riz au lait"),
    (('🍨', _SUCRE), "glace, sorbet"),
    (('🍓', _SUCRE), "fraise, framboise, fruits rouges"),
    (('🍎', _SUCRE), "pomme, compote"),
    (('🍌', _SUCRE), "banane, banana"),
    (('🥐', _MATIN), "croissant, brioche, viennoiserie, pain au chocolat"),
    (('🍞', _MATIN), "pain, bread, toast, tartine"),
    (('🥣', _MATIN), "porridge, granola, muesli, overnight, bowl, céréales"),
    (('🥤', _MATIN), "smoothie, milkshake"),
    (('🍳', _MATIN), "oeuf au plat, oeufs brouillés, brunch, shakshuka"),
    (('🥚', _MATIN), "oeuf, egg, omelette"),
    (('🥗', _VERT), "salade, taboulé, poke, caesar"),
    (('🥑', _VERT), "avocat, guacamole"),
    (('🍆', _VERT), "aubergine, moussaka, ratatouille"),
    (('🥒', _VERT), "courgette, concombre"),
    (('🍄', _VERT), "champignon"),
    (('🥕', _VERT), "carotte, légumes"),
    (('🍅', _VERT), "tomate, gaspacho"),
    (('🥔', _VERT), "pomme de terre, patate, gratin, dauphinois, purée, frites, tartiflette, rösti"),
    (('🧀', _PLAT), "fromage, raclette, fondue"),
    (('🥪', _PLAT), "sandwich, croque-monsieur, croque, panini, club"),
    (('🍔', _PLAT), "burger, hamburger"),
    (('🌮', _PLAT), "taco, fajitas"),
    (('🌯', _PLAT), "wrap, burrito, kebab, quesadilla"),
    (('🍕', _PLAT), "pizza, flammekueche, calzone"),
    (('🍝', _PLAT), "pâtes, spaghetti, lasagnes, tagliatelles, penne, carbonara, bolognaise, macaroni, "
                    "coquillettes, gnocchi, ravioli, cannelloni"),
    (('🍜', _PLAT), "ramen, nouilles, pho, wok, pad thaï, udon"),
    (('🍛', _PLAT), "curry, dahl, dal, tajine, couscous, colombo"),
    (('🍚', _PLAT), "riz, risotto"),
    (('🥘', _PLAT), "paella, chili, mijoté, cocotte, ragoût, blanquette, bourguignon, pot-au-feu, daube, "
                    "hachis parmentier"),
    (('🍲', _PLAT), "soupe, velouté, potage, bouillon, minestrone"),
    (('🥧', _PLAT), "quiche, tourte, feuilleté"),
    (('🍗', _PLAT), "poulet, chicken, dinde, canard"),
    (('🥩', _PLAT), "boeuf, steak, veau, agneau, porc, viande, rôti, côte"),
    (('🌭', _PLAT), "saucisse, hot-dog"),
    (('🐟', _MER), "poisson, saumon, cabillaud, thon, truite, colin, lieu, dorade, sardine, maquereau"),
    (('🦐', _MER), "crevettes, gambas"),
    (('🍣', _MER), "sushi, maki"),
    (('🥟', _PLAT), "dumpling, gyoza, samoussa, nems"),
])


def _emoji_du_nom(nom: str) -> str | None:
    """Premier émoji présent dans le nom (« Banana bread 🍌 » -> « 🍌 »)."""
    for index, caractere in enumerate(nom):
        if ord(caractere) >= 0x2600 and unicodedata.category(caractere) == 'So':
            suivant = nom[index + 1:index + 2]
            return caractere + suivant if suivant == '️' else caractere
    return None


def illustration(nom: str) -> dict:
    """Émoji et couleur de fond qui illustrent une recette d'après son nom."""
    emoji, teinte = _ILLUSTRATIONS.chercher(nom) or ('🍽️', _NEUTRE)
    return {'emoji': _emoji_du_nom(nom) or emoji, 'teinte': teinte}


# --- Rayons du magasin ---

_RAYONS = [
    ('fruits-legumes', 'Fruits & légumes', '🥕',
     "pomme, poire, banane, citron, citron vert, jus de citron, zeste, orange, clémentine, mandarine, pamplemousse, "
     "fraise, framboise, myrtille, cerise, abricot, pêche, nectarine, prune, raisin, kiwi, mangue, ananas, melon, "
     "pastèque, figue, grenade, rhubarbe, avocat, tomate, tomate cerise, carotte, oignon, oignon rouge, échalote, "
     "ail, courgette, aubergine, poivron, concombre, salade, laitue, roquette, mâche, épinard, poireau, brocoli, "
     "chou, chou-fleur, chou de bruxelles, céleri, fenouil, radis, betterave, navet, panais, potiron, potimarron, "
     "courge, butternut, patate douce, pomme de terre, champignon, haricot vert, petits pois, persil, basilic, "
     "coriandre, ciboulette, menthe, aneth, thym, romarin, laurier, gingembre, citronnelle, endive, artichaut, "
     "asperge, cresson, légume, fruit"),
    ('boucherie', 'Boucherie & poisson', '🥩',
     "poulet, blanc de poulet, escalope, dinde, boeuf, steak, steak haché, viande hachée, viande, veau, agneau, "
     "porc, filet mignon, côte, rôti, jambon, lardon, bacon, saucisse, saucisson, chorizo, merguez, canard, magret, "
     "lapin, poisson, saumon, cabillaud, colin, lieu, thon, truite, dorade, sardine, maquereau, crevette, gambas, "
     "moule, noix de saint-jacques, calamar"),
    ('cremerie', 'Crèmerie & frais', '🧀',
     "lait, beurre, crème, crème fraîche, crème liquide, fromage, fromage râpé, fromage blanc, emmental, gruyère, "
     "comté, parmesan, mozzarella, burrata, chèvre, feta, ricotta, mascarpone, reblochon, raclette, cheddar, "
     "roquefort, camembert, brie, yaourt, skyr, petit suisse, oeuf, jaune d'oeuf, blanc d'oeuf, pâte feuilletée, "
     "pâte brisée, pâte sablée, pâte à pizza, tofu, gnocchi, quenelle"),
    ('boulangerie', 'Boulangerie', '🥖',
     "pain, baguette, pain de mie, brioche, pain burger, pain à burger, pain pita, tortilla, wrap, croissant"),
    ('epicerie', 'Épicerie', '🥫',
     "farine, maïzena, fécule, sucre, sucre glace, cassonade, sucre vanillé, sucre roux, sel, fleur de sel, poivre, "
     "huile, huile d'olive, vinaigre, vinaigre balsamique, moutarde, mayonnaise, ketchup, sauce, sauce soja, "
     "sauce tomate, coulis de tomate, concentré de tomate, tomates concassées, pulpe de tomate, pâtes, spaghetti, "
     "tagliatelle, penne, coquillette, macaroni, lasagne, nouille, vermicelle, riz, semoule, couscous, quinoa, "
     "boulgour, lentille, pois chiche, haricot rouge, haricot blanc, flageolet, maïs, olive, câpre, cornichon, "
     "levure, levure chimique, bicarbonate, chocolat, chocolat noir, pépites de chocolat, cacao, miel, "
     "sirop d'érable, confiture, pâte à tartiner, beurre de cacahuète, vanille, extrait de vanille, cannelle, "
     "cumin, curry, paprika, curcuma, muscade, piment, herbes de provence, origan, épice, bouillon, cube, "
     "fond de veau, lait de coco, crème de coco, amande, poudre d'amande, noisette, noix, noix de cajou, pignon, "
     "cacahuète, graine, sésame, flocons d'avoine, avoine, céréale, muesli, granola, biscuit, spéculoos, "
     "chapelure, biscotte, conserve, raisin sec, fruit sec, abricot sec, datte, gélatine, agar-agar, thé, café, "
     "pesto, tahini, harissa, nuoc-mâm"),
    ('boissons', 'Boissons', '🧃',
     "jus, jus d'orange, vin, vin blanc, vin rouge, bière, cidre, eau, eau gazeuse, limonade, sirop, soda, rhum, "
     "porto, cognac, calvados"),
]

_RAYON_EPICERIE = next(
    {'code': code, 'nom': nom, 'emoji': emoji, 'ordre': ordre}
    for ordre, (code, nom, emoji, _mots_cles) in enumerate(_RAYONS) if code == 'epicerie'
)
RAYON_SURGELES = {'code': 'surgeles', 'nom': 'Surgelés', 'emoji': '🧊', 'ordre': len(_RAYONS)}
RAYON_AUTRES = {'code': 'autres', 'nom': 'Autres', 'emoji': '🛒', 'ordre': len(_RAYONS) + 1}

_LEXIQUE_RAYONS = _Lexique(
    ({'code': code, 'nom': nom, 'emoji': emoji, 'ordre': ordre}, mots)
    for ordre, (code, nom, emoji, mots) in enumerate(_RAYONS)
)


def rayon(ingredient: str) -> dict:
    """Rayon du magasin où trouver un ingrédient (« 2 courgettes » -> Fruits & légumes)."""
    mots = set(_mots(ingredient))
    if mots & {'surgele', 'congele'}:
        return RAYON_SURGELES
    trouve = _LEXIQUE_RAYONS.chercher(produit(ingredient)) or RAYON_AUTRES
    if trouve['code'] in ('fruits-legumes', 'boucherie') and mots & {'boite', 'conserve', 'bocal'}:
        return _RAYON_EPICERIE  # « 1 boîte de thon », « 1 bocal de tomates »
    return trouve


# --- Moments du repas ---

MOMENTS = {
    'matin': {
        'emoji': '🥐',
        'puce': 'bg-moutarde-100 text-moutarde-800',
        'choix': 'has-checked:bg-moutarde-100 has-checked:border-moutarde-300 has-checked:text-moutarde-900',
    },
    'midi': {
        'emoji': '🥗',
        'puce': 'bg-basilic-100 text-basilic-800',
        'choix': 'has-checked:bg-basilic-100 has-checked:border-basilic-300 has-checked:text-basilic-900',
    },
    'gouter': {
        'emoji': '🍪',
        'puce': 'bg-rose-100 text-rose-800',
        'choix': 'has-checked:bg-rose-100 has-checked:border-rose-300 has-checked:text-rose-900',
    },
    'soir': {
        'emoji': '🍲',
        'puce': 'bg-violet-100 text-violet-800',
        'choix': 'has-checked:bg-violet-100 has-checked:border-violet-300 has-checked:text-violet-900',
    },
}
MOMENT_PAR_DEFAUT = {
    'emoji': '🍽️',
    'puce': 'bg-creme-200 text-cacao-800',
    'choix': 'has-checked:bg-creme-200 has-checked:border-creme-300 has-checked:text-cacao-900',
}


def style_moment(code: str) -> dict:
    return MOMENTS.get(code, MOMENT_PAR_DEFAUT)
