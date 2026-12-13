// Éditeur de recette (création / modification).
// Les ingrédients, étapes et tags sont édités en listes ; à l'envoi, ils partent
// dans des champs cachés : une ligne par ingrédient/étape, un champ par tag.

// Puces, numéros (« 1. », « 2) ») et émojis en début de ligne.
const PREFIXE_LISTE = /^\s*(?:[-–—•*·▪►▸✓✔→]+\s*|\d+\s*[.):\-–]\s+)/;
const EMOJIS_DEBUT = /^\s*(?:(?:\p{Extended_Pictographic}|\p{Regional_Indicator}|\d️?⃣)[️‍]*\s*)+/u;

function nettoyerLigne(ligne) {
    return ligne
        .replace(EMOJIS_DEBUT, '')
        .replace(PREFIXE_LISTE, '')
        .replace(/\s+/g, ' ')
        .trim();
}

function decouperLignes(texte) {
    return texte.split(/\r?\n/).map(nettoyerLigne).filter(Boolean);
}

function sansAccents(texte) {
    return texte.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').trim();
}

/** "1h30" -> 90, "45 min" -> 45, "1 heure" -> 60 ; null si aucune durée reconnue. */
function enMinutes(texte) {
    const heures = texte.match(/(\d+)\s*h(?:eures?)?\s*(\d+)?/i);
    if (heures) {
        return parseInt(heures[1], 10) * 60 + (heures[2] ? parseInt(heures[2], 10) : 0);
    }
    const minutes = texte.match(/(\d+)\s*(?:min|mn|minutes?)\b/i);
    return minutes ? parseInt(minutes[1], 10) : null;
}

/**
 * Analyse une recette collée (légende Instagram, page de blog...).
 * Reconnaît les titres « Ingrédients » et « Préparation / Étapes », les temps
 * « Préparation : 15 min », et prend la première ligne d'introduction comme nom.
 */
function analyserRecette(texte) {
    const resultat = { nom: '', ingredients: [], etapes: [], preparation: null, cuisson: null };
    const intro = [];
    let section = null;

    for (const brute of texte.split(/\r?\n/)) {
        const ligne = nettoyerLigne(brute);
        if (!ligne || /^(#\S+\s*)+$/.test(ligne)) {
            continue; // ligne vide ou ligne de hashtags
        }
        const bas = sansAccents(ligne);

        const temps = bas.match(/^(?:temps\s+de\s+)?(preparation|cuisson)\s*:?\s*(.+)$/);
        if (temps && temps[2].length < 30 && enMinutes(temps[2]) !== null) {
            resultat[temps[1]] = enMinutes(temps[2]);
            continue;
        }

        if (ligne.length <= 40) {
            if (/^(les\s+)?ingredients?\b/.test(bas)) {
                section = 'ingredients';
                continue;
            }
            if (/^(la\s+)?(preparation|etapes?|instructions?|deroulement|methode|recette)\b/.test(bas)) {
                section = 'etapes';
                continue;
            }
        }

        if (section) {
            resultat[section].push(ligne);
        } else {
            intro.push(ligne);
        }
    }

    if (!resultat.ingredients.length && !resultat.etapes.length && intro.length > 1) {
        // Aucun titre reconnu : première ligne = nom, le reste = ingrédients.
        resultat.ingredients = intro.slice(1);
    }
    resultat.nom = intro[0] && intro[0].length <= 120 ? intro[0] : '';
    return resultat;
}

function redimensionner(zone) {
    zone.style.height = 'auto';
    zone.style.height = `${zone.scrollHeight}px`;
}

function editeurRecette() {
    const donnees = JSON.parse(document.getElementById('donnees-recette').textContent);
    let prochainId = 0;
    const ligne = (texte = '') => ({ id: ++prochainId, texte });
    const versLignes = (textes) => (textes.length ? textes.map((t) => ligne(t)) : [ligne()]);

    return {
        nom: donnees.nom,
        prep: donnees.temps_preparation,
        cuisson: donnees.temps_cuisson,
        ingredients: versLignes(donnees.ingredients),
        etapes: versLignes(donnees.etapes),
        tags: donnees.tags,
        tousLesTags: donnees.tous_les_tags,
        saisieTag: '',
        collerOuvert: false,
        texteColle: '',
        resumeCollage: '',
        modifie: false,
        envoi: false,

        init() {
            window.addEventListener('beforeunload', (event) => {
                if (this.modifie && !this.envoi) {
                    event.preventDefault();
                    event.returnValue = '';
                }
            });
        },

        // --- Valeurs envoyées au serveur ---

        get total() {
            return (Number(this.prep) || 0) + (Number(this.cuisson) || 0);
        },

        texteListe(liste) {
            return this[liste].map((l) => nettoyerLigne(l.texte)).filter(Boolean).join('\n');
        },

        nbRemplies(liste) {
            return this[liste].filter((l) => l.texte.trim()).length;
        },

        // --- Listes : ingrédients et étapes ---

        focaliser(liste, id, finDeLigne = true) {
            this.$nextTick(() => {
                const champ = document.getElementById(`${liste}-${id}`);
                if (!champ) return;
                champ.focus();
                if (finDeLigne) {
                    const fin = champ.value.length;
                    champ.setSelectionRange(fin, fin);
                }
            });
        },

        ajouter(liste, apresId = null, texte = '') {
            const nouvelle = ligne(texte);
            const index = apresId === null
                ? this[liste].length
                : this[liste].findIndex((l) => l.id === apresId) + 1;
            this[liste].splice(index, 0, nouvelle);
            this.modifie = true;
            this.focaliser(liste, nouvelle.id);
        },

        supprimer(liste, id, focaliserPrecedente = false) {
            const index = this[liste].findIndex((l) => l.id === id);
            if (this[liste].length === 1) {
                this[liste][0].texte = '';
                this.focaliser(liste, this[liste][0].id);
                return;
            }
            this[liste].splice(index, 1);
            this.modifie = true;
            if (focaliserPrecedente) {
                this.focaliser(liste, this[liste][Math.max(0, index - 1)].id);
            }
        },

        deplacer(liste, id, sens) {
            const i = this[liste].findIndex((l) => l.id === id);
            const j = i + sens;
            if (j < 0 || j >= this[liste].length) return;
            const [element] = this[liste].splice(i, 1);
            this[liste].splice(j, 0, element);
            this.modifie = true;
            this.focaliser(liste, id);
        },

        // Entrée : nouvelle ligne juste après (ou passage à la suivante si elle est vide).
        entree(liste, item, event) {
            event.preventDefault();
            const index = this[liste].findIndex((l) => l.id === item.id);
            const suivante = this[liste][index + 1];
            if (suivante && !suivante.texte.trim()) {
                this.focaliser(liste, suivante.id);
            } else if (item.texte.trim()) {
                this.ajouter(liste, item.id);
            }
        },

        // Retour arrière sur une ligne vide : la supprime et remonte.
        effacer(liste, item, event) {
            if (item.texte === '' && this[liste].length > 1) {
                event.preventDefault();
                this.supprimer(liste, item.id, true);
            }
        },

        // Coller plusieurs lignes : une ligne par élément.
        coller(liste, item, event) {
            const texte = event.clipboardData.getData('text');
            if (!/\r?\n/.test(texte.trim())) return;
            event.preventDefault();
            const nouvelles = decouperLignes(texte).map((t) => ligne(t));
            if (!nouvelles.length) return;
            const index = this[liste].findIndex((l) => l.id === item.id);
            const remplacer = !item.texte.trim();
            this[liste].splice(remplacer ? index : index + 1, remplacer ? 1 : 0, ...nouvelles);
            this.modifie = true;
            this.focaliser(liste, nouvelles[nouvelles.length - 1].id);
        },

        // --- Tags ---

        aLeTag(nom) {
            return this.tags.some((t) => sansAccents(t) === sansAccents(nom));
        },

        get tagsProposes() {
            const recherche = sansAccents(this.saisieTag);
            return this.tousLesTags.filter(
                (t) => !this.aLeTag(t) && (!recherche || sansAccents(t).includes(recherche)),
            );
        },

        get nouveauTagPossible() {
            const saisie = this.saisieTag.trim();
            return saisie !== ''
                && !this.aLeTag(saisie)
                && !this.tousLesTags.some((t) => sansAccents(t) === sansAccents(saisie));
        },

        ajouterTag(nom) {
            nom = nom.replace(/,/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 100);
            if (!nom) return;
            nom = this.tousLesTags.find((t) => sansAccents(t) === sansAccents(nom)) || nom;
            if (!this.aLeTag(nom)) {
                this.tags.push(nom);
                this.modifie = true;
            }
            this.saisieTag = '';
        },

        retirerTag(nom) {
            this.tags = this.tags.filter((t) => t !== nom);
            this.modifie = true;
        },

        toucheTag(event) {
            if (event.key === 'Enter' || event.key === ',') {
                event.preventDefault();
                this.ajouterTag(this.saisieTag);
            } else if (event.key === 'Backspace' && !this.saisieTag && this.tags.length) {
                this.tags.pop();
                this.modifie = true;
            }
        },

        // --- Temps ---

        ajusterTemps(champ, delta) {
            this[champ] = Math.max(0, (Number(this[champ]) || 0) + delta);
            this.modifie = true;
        },

        // --- Collage d'une recette entière ---

        remplirDepuisTexte() {
            const recette = analyserRecette(this.texteColle);
            const ajouts = [];
            const estVide = (liste) => this[liste].every((l) => !l.texte.trim());

            if (recette.nom && !this.nom.trim()) {
                this.nom = recette.nom;
                ajouts.push('le nom');
            }
            for (const [liste, libelle] of [['ingredients', 'ingrédient'], ['etapes', 'étape']]) {
                if (!recette[liste].length) continue;
                const nouvelles = recette[liste].map((t) => ligne(t));
                this[liste] = estVide(liste)
                    ? nouvelles
                    : [...this[liste].filter((l) => l.texte.trim()), ...nouvelles];
                ajouts.push(`${nouvelles.length} ${libelle}${nouvelles.length > 1 ? 's' : ''}`);
            }
            if (recette.preparation !== null && !Number(this.prep)) {
                this.prep = recette.preparation;
                ajouts.push('le temps de préparation');
            }
            if (recette.cuisson !== null && !Number(this.cuisson)) {
                this.cuisson = recette.cuisson;
                ajouts.push('le temps de cuisson');
            }

            if (ajouts.length) {
                this.resumeCollage = `Ajouté : ${ajouts.join(', ')}. Vérifie et ajuste si besoin.`;
                this.texteColle = '';
                this.collerOuvert = false;
                this.modifie = true;
            } else {
                this.resumeCollage = 'Rien reconnu : ajoute des titres « Ingrédients » et « Préparation » dans le texte.';
            }
        },
    };
}
