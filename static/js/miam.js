// Outils communs à toutes les pages (composants Alpine.js).

/** Minuscules sans accents ni ligatures, pour comparer des textes : « Œufs » -> « oeufs ». */
function sansAccents(texte) {
    return (texte || '')
        .toLowerCase()
        .replace(/œ/g, 'oe')
        .replace(/æ/g, 'ae')
        .normalize('NFD')
        .replace(/[̀-ͯ]/g, '')
        .trim();
}

/** Durée lisible, comme le filtre de template « duree » : 45 -> « 45 min », 75 -> « 1 h 15 ». */
function dureeLisible(minutes) {
    minutes = Number(minutes) || 0;
    if (minutes < 60) return `${minutes} min`;
    const heures = Math.floor(minutes / 60);
    const reste = minutes % 60;
    return reste ? `${heures} h ${String(reste).padStart(2, '0')}` : `${heures} h`;
}

/**
 * Garde l'écran allumé (pratique en cuisine ou au magasin).
 * Le bouton n'apparaît que si le navigateur le permet (HTTPS ou localhost).
 */
function ecranAllume() {
    return {
        dispo: 'wakeLock' in navigator,
        actif: false,
        verrou: null,

        init() {
            // Le verrou saute quand l'onglet passe en arrière-plan : on le reprend au retour.
            document.addEventListener('visibilitychange', () => {
                if (this.actif && document.visibilityState === 'visible') this.verrouiller();
            });
        },

        async verrouiller() {
            try {
                this.verrou = await navigator.wakeLock.request('screen');
                this.actif = true;
            } catch {
                this.actif = false;
            }
        },

        async basculer() {
            if (this.actif) {
                this.actif = false;
                await this.verrou?.release();
                this.verrou = null;
            } else {
                await this.verrouiller();
            }
        },
    };
}

/**
 * Liste des recettes : la recherche filtre les cartes affichées à chaque frappe.
 * Si la page a été chargée avec une recherche et qu'on l'élargit, on recharge
 * la page pour récupérer les recettes qui n'étaient pas affichées.
 */
function listeRecettes(rechercheChargee) {
    const base = sansAccents(rechercheChargee);

    return {
        q: rechercheChargee,
        nb: 0,
        minuteur: null,

        init() {
            this.filtrer(false);
            this.$watch('q', () => this.filtrer(true));
            // Après un rechargement dû à la recherche, on rend la main dans le champ pour continuer à taper.
            if (sessionStorage.getItem('recherche-en-cours')) {
                sessionStorage.removeItem('recherche-en-cours');
                const champ = this.$refs.recherche;
                champ.focus();
                champ.setSelectionRange(champ.value.length, champ.value.length);
            }
            // « / » place le curseur dans la recherche, comme sur beaucoup de sites.
            window.addEventListener('keydown', (event) => {
                const cible = event.target.tagName;
                if (event.key === '/' && !['INPUT', 'TEXTAREA', 'SELECT'].includes(cible)) {
                    event.preventDefault();
                    this.$refs.recherche.focus();
                }
            });
        },

        filtrer(majUrl) {
            const terme = sansAccents(this.q);
            clearTimeout(this.minuteur);
            if (base && !terme.includes(base)) {
                this.minuteur = setTimeout(() => {
                    sessionStorage.setItem('recherche-en-cours', '1');
                    this.$refs.formulaire.requestSubmit();
                }, 450);
                return;
            }
            let nb = 0;
            this.$root.querySelectorAll('[data-recherche]').forEach((carte) => {
                const visible = !terme || carte.dataset.recherche.includes(terme);
                carte.hidden = !visible;
                if (visible) nb += 1;
            });
            this.nb = nb;
            if (majUrl) {
                // L'adresse garde la recherche : retour arrière et rechargement la conservent.
                const url = new URL(window.location.href);
                if (terme) url.searchParams.set('q', this.q.trim());
                else url.searchParams.delete('q');
                window.history.replaceState(null, '', url);
            }
        },
    };
}

/**
 * Mode cuisine d'une fiche recette : ingrédients et étapes à cocher au fil de la préparation.
 * L'avancement est gardé le temps de la session de l'onglet.
 */
function modeCuisine(id, nbEtapes) {
    const cle = `cuisine-${id}`;
    const etat = JSON.parse(sessionStorage.getItem(cle) || '{}');

    return {
        ingredients: etat.ingredients || [],
        etapes: etat.etapes || [],

        get etapeEnCours() {
            for (let i = 0; i < nbEtapes; i += 1) {
                if (!this.etapes.includes(i)) return i;
            }
            return -1;
        },

        get commence() {
            return this.ingredients.length > 0 || this.etapes.length > 0;
        },

        fait(liste, index) {
            return this[liste].includes(index);
        },

        basculer(liste, index) {
            this[liste] = this.fait(liste, index)
                ? this[liste].filter((i) => i !== index)
                : [...this[liste], index];
            sessionStorage.setItem(cle, JSON.stringify({ ingredients: this.ingredients, etapes: this.etapes }));
        },

        recommencer() {
            this.ingredients = [];
            this.etapes = [];
            sessionStorage.removeItem(cle);
        },
    };
}

/** Retour à la page précédente du site si possible (conserve filtres et position), sinon au lien donné. */
function retour(event) {
    if (document.referrer.startsWith(window.location.origin) && window.history.length > 1) {
        event.preventDefault();
        window.history.back();
    }
}
