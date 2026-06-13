import * as State from './state.js';
import { createModCard } from './components_card.js';
import { createDependenciesList } from './components_deps.js';

export const callbacks = {
    toggleMod: null,
    deleteMod: null,
    updateMod: null,
    installAndReload: null,
    fixDependencies: null,
    scrollToMod: null,
    forceSync: null
};

export function setCallbacks(cbObj) {
    Object.assign(callbacks, cbObj);
}

export function renderMods(filterText = '') {
    const container = document.getElementById('mods-container');
    while(container.firstChild) container.removeChild(container.firstChild);
    let count = 0;

    State.getMods().forEach(mod => {
        const title = (mod.remote_data && mod.remote_data.title) || mod.name;
        if (filterText && !mod.name.toLowerCase().includes(filterText) && !title.toLowerCase().includes(filterText)) {
            return;
        }
        count++;
        container.appendChild(createModCard(mod));
    });

    document.getElementById('mod-count').innerText = count;
}

export function replaceCardInDom(modData) {
    const oldCard = document.getElementById(`mod-card-${modData.name}`);
    const newCard = createModCard(modData);
    if (oldCard) {
        oldCard.parentNode.replaceChild(newCard, oldCard);
    } else {
        document.getElementById('mods-container').appendChild(newCard);
    }
}

export function replaceDepPanelInDom(modName) {
    const oldPanel = document.getElementById(`deps-${modName}`);
    if (oldPanel && !oldPanel.classList.contains('d-none')) {
        const mod = State.getModByName(modName);
        if (mod) {
            const depsHtml = createDependenciesList(mod);
            while(oldPanel.firstChild) oldPanel.removeChild(oldPanel.firstChild);
            oldPanel.appendChild(depsHtml);
        }
    }
}
