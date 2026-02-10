document.addEventListener('DOMContentLoaded', () => {
    const container = document.getElementById('menu-container');
    const emptyState = document.getElementById('empty-state');
    const btnReset = document.getElementById('btn-reset-menu');
    
    // Récupération des données
    const savedMenu = localStorage.getItem('savedMenu'); 

    // --- GESTION DU BOUTON RESET ---
    if (btnReset) {
        btnReset.addEventListener('click', () => {
            if (confirm("Veux-tu vraiment effacer ton menu de la semaine ?")) {
                localStorage.removeItem('savedMenu');
                // On recharge pour réafficher l'état vide proprement
                window.location.reload();
            }
        });
    }

    // --- GESTION DE L'ETAT VIDE ---
    if (!savedMenu) {
        // On cache le skeleton loader et on affiche l'image "Vide"
        container.style.display = 'none'; 
        if (emptyState) {
            emptyState.classList.remove('hidden');
            emptyState.classList.add('flex');
        }
        return;
    }

    // --- TRAITEMENT DES DONNEES ---
    const menuData = JSON.parse(savedMenu);
    
    // Etape 1 : Regrouper les données par jour pour faire de belles cartes
    // Structure cible : { "Lundi": { "Midi": {...}, "Soir": {...} }, "Mardi": ... }
    const planningSemaine = {};
    const ordreJours = ['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi', 'Dimanche'];

    // On initialise la structure pour être sûr de l'ordre
    ordreJours.forEach(jour => {
        planningSemaine[jour] = { Midi: null, Soir: null };
    });

    // On remplit avec les données du localStorage
    // Les clés sont du type "Lundi Midi", "Mardi Soir"...
    for (const [key, data] of Object.entries(menuData)) {
        const parts = key.split(' '); // Sépare "Lundi" et "Midi"
        if (parts.length === 2) {
            const jour = parts[0];
            const moment = parts[1]; // "Midi" ou "Soir"
            
            // On vérifie que le jour existe bien dans notre structure
            if (planningSemaine[jour]) {
                planningSemaine[jour][moment] = data;
            }
        }
    }

    // --- GENERATION DU HTML ---
    let html = '';

    ordreJours.forEach(jour => {
        const repasMidi = planningSemaine[jour].Midi;
        const repasSoir = planningSemaine[jour].Soir;

        // On n'affiche la carte que s'il y a au moins un truc prévu ce jour-là
        // (Ou si tu veux afficher les jours vides, retire cette condition)
        if (repasMidi || repasSoir) {
            
            html += `
            <article class="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden flex flex-col hover:shadow-md transition-shadow h-full">
                <div class="bg-indigo-50 px-4 py-3 border-b border-indigo-100 flex justify-between items-center">
                    <h3 class="font-bold text-indigo-900 text-lg capitalize">${jour}</h3>
                    <span class="text-xs font-semibold text-indigo-400 bg-white px-2 py-1 rounded-full border border-indigo-100">
                        ${(repasMidi ? 1 : 0) + (repasSoir ? 1 : 0)} Repas
                    </span>
                </div>

                <div class="p-4 flex flex-col gap-6 h-full justify-center">
                    
                    <div class="relative pl-10">
                        <div class="absolute left-0 top-1 w-8 h-8 rounded-full bg-orange-100 flex items-center justify-center text-orange-500">
                            <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 3v1m0 16v1m9-9h-1M4 12H3m15.364 6.364l-.707-.707M6.343 6.343l-.707-.707m12.728 0l-.707.707M6.343 17.657l-.707.707M16 12a4 4 0 11-8 0 4 4 0 018 0z"></path></svg>
                        </div>
                        
                        <span class="text-xs font-bold text-gray-400 uppercase tracking-wide">Midi</span>
                        <div class="mt-1">
                            ${genererLigneRepas(repasMidi)}
                        </div>
                    </div>

                    <div class="border-t border-gray-100 w-full"></div>

                    <div class="relative pl-10">
                        <div class="absolute left-0 top-1 w-8 h-8 rounded-full bg-indigo-100 flex items-center justify-center text-indigo-500">
                            <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M20.354 15.354A9 9 0 018.646 3.646 9.003 9.003 0 0012 21a9.003 9.003 0 008.354-5.646z"></path></svg>
                        </div>
                        
                        <span class="text-xs font-bold text-gray-400 uppercase tracking-wide">Soir</span>
                        <div class="mt-1">
                            ${genererLigneRepas(repasSoir)}
                        </div>
                    </div>
                </div>
            </article>
            `;
        }
    });

    // Si après avoir bouclé, html est vide (ex: l'utilisateur a généré mais rien coché), on affiche l'état vide
    if (html === '') {
        container.style.display = 'none';
        emptyState.classList.remove('hidden');
        emptyState.classList.add('flex');
    } else {
        container.innerHTML = html;
    }

});

// Petite fonction utilitaire pour propreter le code HTML des liens
function genererLigneRepas(data) {
    if (!data) {
        return '<span class="text-gray-300 italic text-sm">Rien de prévu</span>';
    }

    if (data.url) {
        // C'est une recette cliquable -> Lien Bleu/Indigo
        return `<a href="${data.url}" class="text-indigo-600 hover:text-indigo-800 font-semibold hover:underline transition-colors block text-base truncate" title="${data.nom}">
            ${data.nom}
        </a>`;
    } else {
        // C'est un message d'erreur ou "Aucune recette" -> Texte Gris/Rouge
        // On nettoie un peu le texte si besoin
        const isError = data.nom.includes('Aucune');
        return `<span class="${isError ? 'text-red-400' : 'text-gray-600'} text-sm italic font-medium">
            ${data.nom}
        </span>`;
    }
}