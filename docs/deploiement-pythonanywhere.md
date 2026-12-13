# Mise en production sur PythonAnywhere (gratuit, accès privé)

Hypothèses : compte `ClemLazz31`, app servie sur `https://clemlazz31.pythonanywhere.com`, code dans `~/MiamPlanner`.
Adapter ces noms si besoin.

## 0. En local, avant chaque déploiement

```bash
python manage.py test recettes
python manage.py tailwind build      # CSS minifié dans theme/static/css/dist/
git add -A && git commit -m "..." && git push
```

## 1. Récupérer le code (console Bash de PythonAnywhere)

Première fois :

```bash
cd ~
git clone https://github.com/ClementLazzarini/MiamPlanner.git
cd MiamPlanner
mkvirtualenv --python=python3.13 miamplanner   # prendre la version la plus récente proposée
pip install -r requirements.txt
```

Si le dépôt est déjà cloné : `cd ~/MiamPlanner && git pull && workon miamplanner && pip install -r requirements.txt`.

## 2. Créer le fichier `.env` de production

```bash
cd ~/MiamPlanner
python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"
nano .env
```

Contenu (coller la clé générée entre apostrophes) :

```
DJANGO_DEBUG=False
DJANGO_SECRET_KEY='colle-ici-la-cle-generee'
DJANGO_ALLOWED_HOSTS=clemlazz31.pythonanywhere.com
DJANGO_CSRF_TRUSTED_ORIGINS=https://clemlazz31.pythonanywhere.com
DJANGO_SECURE_SSL_REDIRECT=False
```

> L'ancienne clé secrète figure dans l'historique Git public : ne jamais la réutiliser.

## 3. Base de données et fichiers statiques

```bash
python manage.py migrate                       # crée aussi les moments Matin/Midi/Goûter/Soir
python manage.py collectstatic --noinput
python manage.py check --deploy                # doit afficher « no issues »
```

Base vide en ligne ? Deux options :
- `python manage.py createsuperuser` (cocher « staff » est automatique pour un superuser) ;
- ou envoyer ton `db.sqlite3` local dans `~/MiamPlanner/` via l'onglet **Files**, puis relancer `python manage.py migrate`.

## 4. Onglet Web

1. **Add a new web app** (ou modifier l'existante) → *Manual configuration* → même version de Python que le virtualenv.
2. **Virtualenv** : `/home/ClemLazz31/.virtualenvs/miamplanner`
3. **Source code / Working directory** : `/home/ClemLazz31/MiamPlanner`
4. **WSGI configuration file** : remplacer tout le contenu par :

   ```python
   import os
   import sys

   path = '/home/ClemLazz31/MiamPlanner'
   if path not in sys.path:
       sys.path.insert(0, path)

   os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'

   from django.core.wsgi import get_wsgi_application
   application = get_wsgi_application()
   ```

   (Le fichier `.env` est chargé par `config/settings.py`, rien d'autre à faire.)
5. **Static files** : URL `/static/` → Directory `/home/ClemLazz31/MiamPlanner/staticfiles`
6. **Security** : activer **Force HTTPS**.
7. Optionnel : **Password protection**, si proposé sur ton offre (double barrière avant la connexion Django).
8. Cliquer **Reload**.

## 5. Vérifier

- `https://clemlazz31.pythonanywhere.com/` → redirige vers la page de connexion ;
- connexion → liste des recettes stylée (si le CSS manque : revoir le mapping `/static/` et `collectstatic`) ;
- générer un menu → visible ensuite depuis ton téléphone ;
- en cas d'erreur 500 : onglet Web → *Error log*.

## 6. Entretien

- **Prolonger l'app** : se connecter à PythonAnywhere et cliquer **Run until…** dans l'onglet Web avant l'échéance (1 mois pour les comptes créés après le 15/01/2026, 3 mois avant), sinon le site est mis en pause.
- **Mettre à jour** : `cd ~/MiamPlanner && git pull && workon miamplanner && pip install -r requirements.txt && python manage.py migrate && python manage.py collectstatic --noinput`, puis **Reload**.
- **Sauvegarder** : télécharger `~/MiamPlanner/db.sqlite3` de temps en temps (onglet Files). Un compte gratuit inactif trop longtemps peut être supprimé.
