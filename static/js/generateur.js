// Générateur de menu (composant Alpine.js).
// - Chaque créneau (« lundi_midi »...) s'active d'un clic ; l'état est mémorisé dans le navigateur.
// - Filtres par tags facultatifs pour chaque créneau, mémorisés eux aussi. Le tag de la saison
//   en cours est pré-sélectionné, et les tags de saison s'excluent entre eux (« Été » retire « Hiver »).

function generateur() {
    const config = JSON.parse(document.getElementById('config-generateur').textContent);
    const estSaison = (tag) => config.tags_saison.includes(tag.toLowerCase());

    const actifs = {};
    const tags = {};
    for (const { id } of config.creneaux) {
        actifs[id] = localStorage.getItem(`${id}_idee`) === 'true';
        const memorises = JSON.parse(localStorage.getItem(`${id}_tags`) || '[]')
            .filter((tag) => config.tags.includes(tag) && !estSaison(tag));
        tags[id] = config.saison ? [config.saison, ...memorises] : memorises;
    }

    const idsDuMoment = (code) => config.creneaux.filter((c) => code === '*' || c.moment === code).map((c) => c.id);
    const idsDuJour = (prefixe) => config.creneaux.filter((c) => c.id.startsWith(`${prefixe}_`)).map((c) => c.id);

    return {
        actifs,
        tags,
        ouvert: null,

        get nb() {
            return Object.values(this.actifs).filter(Boolean).length;
        },

        definir(id, valeur) {
            this.actifs[id] = valeur;
            localStorage.setItem(`${id}_idee`, valeur);
            if (!valeur && this.ouvert === id) this.ouvert = null;
        },

        basculerGroupe(ids, valeur) {
            const cible = valeur === undefined ? !ids.every((id) => this.actifs[id]) : valeur;
            ids.forEach((id) => this.definir(id, cible));
        },

        basculerMoment(code, valeur) {
            this.basculerGroupe(idsDuMoment(code), valeur);
        },

        basculerJour(prefixe) {
            this.basculerGroupe(idsDuJour(prefixe));
        },

        tousActifs(code) {
            return idsDuMoment(code).every((id) => this.actifs[id]);
        },

        jourComplet(prefixe) {
            return idsDuJour(prefixe).every((id) => this.actifs[id]);
        },

        jourActif(prefixe) {
            return idsDuJour(prefixe).some((id) => this.actifs[id]);
        },

        ouvrir(id) {
            this.ouvert = this.ouvert === id ? null : id;
        },

        aLeTag(id, tag) {
            return this.tags[id].includes(tag);
        },

        basculerTag(id, tag) {
            let liste = this.tags[id];
            if (liste.includes(tag)) {
                liste = liste.filter((t) => t !== tag);
            } else {
                if (estSaison(tag)) liste = liste.filter((t) => !estSaison(t));
                liste = [...liste, tag];
            }
            this.tags[id] = liste;
            localStorage.setItem(`${id}_tags`, JSON.stringify(liste.filter((t) => !estSaison(t))));
        },

        resume(id) {
            return this.tags[id].length ? this.tags[id].map((t) => `#${t}`).join(' ') : 'au hasard';
        },
    };
}
