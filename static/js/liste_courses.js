// Liste de courses : articles cochés mémorisés dans le navigateur (par menu),
// copie et partage du reste à acheter, rangé par rayon.

function listeCourses(menuId) {
    const cleStockage = `courses-${menuId}`;

    return {
        coches: JSON.parse(localStorage.getItem(cleStockage) || '[]'),
        copie: false,
        partageDispo: typeof navigator.share === 'function',

        get restants() {
            return [...this.$root.querySelectorAll('[data-article]')]
                .filter((el) => !this.estCoche(el.dataset.article)).length;
        },

        estCoche(cle) {
            return this.coches.includes(cle);
        },

        basculer(cle) {
            this.coches = this.estCoche(cle)
                ? this.coches.filter((c) => c !== cle)
                : [...this.coches, cle];
            localStorage.setItem(cleStockage, JSON.stringify(this.coches));
        },

        toutDecocher() {
            this.coches = [];
            localStorage.removeItem(cleStockage);
        },

        // Texte à copier ou partager : ce qui reste à acheter, rayon par rayon.
        texteRestant() {
            const lignes = [];
            let rayon = null;
            this.$root.querySelectorAll('[data-article]').forEach((el) => {
                if (this.estCoche(el.dataset.article)) return;
                if (el.dataset.rayon !== rayon) {
                    rayon = el.dataset.rayon;
                    lignes.push(lignes.length ? `\n${rayon}` : rayon);
                }
                lignes.push(`- ${el.dataset.texte}`);
            });
            return lignes.join('\n');
        },

        async copier() {
            const texte = this.texteRestant();
            try {
                await navigator.clipboard.writeText(texte);
            } catch {
                // Repli pour les navigateurs sans API presse-papiers (page non HTTPS).
                const zone = document.createElement('textarea');
                zone.value = texte;
                document.body.appendChild(zone);
                zone.select();
                document.execCommand('copy');
                zone.remove();
            }
            this.copie = true;
            setTimeout(() => { this.copie = false; }, 2000);
        },

        async partager() {
            try {
                await navigator.share({ title: 'Liste de courses', text: this.texteRestant() });
            } catch {
                // Partage annulé par l'utilisateur : rien à faire.
            }
        },
    };
}
