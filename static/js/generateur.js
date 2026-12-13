// Générateur de menu.
// - Raccourcis : activer/désactiver d'un coup tous les créneaux d'un moment (ou tous).
// - Tags de saison : ils s'excluent mutuellement dans un même créneau
//   (cocher « Été » décoche « Hiver », etc.).
// L'état de chaque interrupteur « Générer » est géré par Alpine.js dans le template.

/**
 * Bascule tous les créneaux d'un moment.
 * @param {string} code  code du moment ("midi"...), ou "*" pour tous les créneaux
 * @param {boolean} [valeur]  état forcé ; sinon on active tout, ou on désactive si tout était déjà actif
 */
function basculerMoment(code, valeur) {
    if (valeur === undefined) {
        const selecteur = code === '*' ? 'input[id$="_idee"]' : `input[data-moment="${code}"]`;
        const cases = [...document.querySelectorAll(selecteur)];
        valeur = !cases.every((c) => c.checked);
    }
    window.dispatchEvent(new CustomEvent('basculer-moment', { detail: { code, valeur } }));
}

document.addEventListener('DOMContentLoaded', () => {
    const seasonTagsElement = document.getElementById('season-tags-data');
    const seasonTags = seasonTagsElement ? JSON.parse(seasonTagsElement.textContent) : [];
    const form = document.getElementById('form-generateur');

    if (!form || seasonTags.length === 0) {
        return;
    }

    form.addEventListener('change', (event) => {
        const checkbox = event.target;
        if (!checkbox.name || !checkbox.name.endsWith('_tags') || !checkbox.checked) {
            return;
        }
        if (!seasonTags.includes(checkbox.value.toLowerCase())) {
            return;
        }

        form.querySelectorAll(`input[name="${checkbox.name}"]`).forEach((sibling) => {
            if (sibling !== checkbox && seasonTags.includes(sibling.value.toLowerCase())) {
                sibling.checked = false;
            }
        });
    });
});
