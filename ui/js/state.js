// --- state.js ---
// Centralized state management for mods and UI

export const BUILT_IN_MODS = ['base', 'core', 'elevated-rails', 'quality', 'space-age'];
export const PORTAL_BASE_URL = 'https://mods.factorio.com/mod/';
export const THUMBNAIL_CDN = 'https://mods-data.factorio.com';

let modsList = [];
let activeFetches = new Set(); // Mods currently fetching from remote
let activeDownloads = new Map(); // name -> { downloaded, total }
let expandedPanels = new Set(); // Set of mod names with open dependency panels
let selectedMods = new Set(); // Set of mod names checked for mass action

export function getMods() {
    return modsList;
}

export function setMods(newList) {
    modsList = newList;
}

export function getModByName(name) {
    return modsList.find(m => m.name === name);
}

export function updateModInState(updatedMod) {
    if (!updatedMod) return;
    const idx = modsList.findIndex(m => m.name === updatedMod.name);
    if (idx !== -1) {
        if (!updatedMod.remote_data && modsList[idx].remote_data) {
            updatedMod.remote_data = modsList[idx].remote_data;
        }
        modsList[idx] = updatedMod;
    } else {
        modsList.push(updatedMod);
    }
}

export function removeModFromState(name) {
    modsList = modsList.filter(m => m.name !== name);
    selectedMods.delete(name);
}

export function addActiveFetch(name) {
    activeFetches.add(name);
}

export function removeActiveFetch(name) {
    activeFetches.delete(name);
}

export function isFetching(name) {
    return activeFetches.has(name);
}

export function setDownloadProgress(name, downloaded, total) {
    activeDownloads.set(name, { downloaded, total });
}

export function clearDownloadProgress(name) {
    activeDownloads.delete(name);
}

export function getDownloadProgress(name) {
    return activeDownloads.get(name);
}

export function isPanelExpanded(name) {
    return expandedPanels.has(name);
}

export function togglePanel(name) {
    if (expandedPanels.has(name)) {
        expandedPanels.delete(name);
        return false;
    } else {
        expandedPanels.add(name);
        return true;
    }
}

export function isModSelected(name) {
    return selectedMods.has(name);
}

export function toggleModSelection(name, isSelected) {
    if (isSelected) {
        selectedMods.add(name);
    } else {
        selectedMods.delete(name);
    }
}

export function getSelectedMods() {
    return Array.from(selectedMods);
}

export function clearSelectedMods() {
    selectedMods.clear();
}

// Active installs (mods currently being installed/updated — for card-level progress)
let activeInstalls = new Set();

export function addActiveInstall(name) {
    activeInstalls.add(name);
}

export function removeActiveInstall(name) {
    activeInstalls.delete(name);
}

export function isInstalling(name) {
    return activeInstalls.has(name);
}
