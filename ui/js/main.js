import * as State from './state.js';
import * as API from './api.js';
import * as Components from './components.js';

// ---- Initialization ----

window.onload = async function () {
    setStatus("Connecting to backend...");

    eel.expose(update_mod_card_js);
    eel.expose(show_alert);
    eel.expose(update_download_progress);

    Components.setCallbacks({
        toggleMod,
        deleteMod: requestDeleteMod,
        updateMod: (name) => { /* handled by installSpecificRelease now but keep for safety */ },
        installAndReload: installModByName,
        installSpecificRelease,
        fixDependencies,
        scrollToMod,
        forceSync
    });

    document.getElementById('btn-select-folder').addEventListener('click', selectModsFolder);
    document.getElementById('search-input').addEventListener('input', () => Components.renderMods(document.getElementById('search-input').value));
    document.getElementById('btn-install-mod').addEventListener('click', () => {
        const id = document.getElementById('install-id-input').value.trim();
        if (id) installModByName(id);
    });
    document.getElementById('btn-check-updates').addEventListener('click', checkUpdates);
    document.getElementById('btn-mass-enable').addEventListener('click', () => massAction('enable'));
    document.getElementById('btn-mass-disable').addEventListener('click', () => massAction('disable'));
    document.getElementById('btn-mass-delete').addEventListener('click', () => massAction('delete'));

    const config = await API.initConfig();
    document.getElementById('mods-folder-path').value = config.mods_dir;

    setStatus("Scanning local mods...");
    await API.scanLocal();

    setStatus("Ready");
    Components.renderMods();

    const modsToSync = State.getMods()
        .filter(m => !State.BUILT_IN_MODS.includes(m.name))
        .map(m => m.name);
    
    API.syncMods(modsToSync);
    Components.renderMods(); // Re-render to show syncing tags
};

// ---- DOM Helpers ----

function setStatus(text) {
    document.getElementById('global-status').innerText = text;
}

// ---- Callbacks from Python ----

function update_mod_card_js(mod_data) {
    State.removeActiveFetch(mod_data.name);
    State.updateModInState(mod_data);
    Components.replaceCardInDom(mod_data);
}

function update_download_progress(mod_name, downloaded, total) {
    State.setDownloadProgress(mod_name, downloaded, total);
    Components.replaceCardInDom(State.getModByName(mod_name));
    State.getMods().forEach(m => {
        if (State.isPanelExpanded(m.name)) {
            Components.replaceDepPanelInDom(m.name);
        }
    });
}

function show_alert(msg) {
    showCustomConfirm(msg, () => {});
}

// ---- Actions ----

function forceSync(name) {
    API.syncMods([name]);
    Components.replaceCardInDom(State.getModByName(name)); // Re-render to show spinner
}

async function toggleMod(name, enable) {
    const result = enable ? await API.enableMod(name) : await API.disableMod(name);
    State.updateModInState(result);
    Components.replaceCardInDom(result || State.getModByName(name));
    State.getMods().forEach(m => {
        if (State.isPanelExpanded(m.name)) Components.replaceDepPanelInDom(m.name);
    });
}

function requestDeleteMod(name) {
    showCustomConfirm(`Are you sure you want to delete ${name}?`, async () => {
        const result = await API.deleteMod(name);
        if (result) {
            State.removeModFromState(name);
            const card = document.getElementById(`mod-card-${name}`);
            if (card) card.remove();
            document.getElementById('mod-count').innerText = document.querySelectorAll('.mod-card').length;
        } else {
            showCustomConfirm("Failed to delete mod.", () => {});
        }
    });
}

async function installSpecificRelease(name, version) {
    setStatus(`Installing ${name} v${version}...`);
    State.addActiveInstall(name);
    State.setDownloadProgress(name, 0, 0);
    Components.replaceCardInDom(State.getModByName(name));

    const result = await API.installSpecificRelease(name, version);
    
    State.removeActiveInstall(name);
    State.clearDownloadProgress(name);
    
    setStatus("Ready");
    if (result) {
        State.updateModInState(result);
        Components.replaceCardInDom(result);
    } else {
        Components.replaceCardInDom(State.getModByName(name));
        showCustomConfirm("Failed to install version. See logs for details.", () => {});
    }
}

async function installModByName(name) {
    setStatus(`Installing ${name}...`);
    State.addActiveInstall(name);
    State.setDownloadProgress(name, 0, 0);
    if (State.getModByName(name)) {
        Components.replaceCardInDom(State.getModByName(name));
    }

    const result = await API.installLatestRelease(name);
    
    State.removeActiveInstall(name);
    State.clearDownloadProgress(name);
    
    setStatus("Ready");
    if (result) {
        State.updateModInState(result);
        document.getElementById('install-id-input').value = "";
        Components.renderMods(document.getElementById('search-input').value);
    } else {
        if (State.getModByName(name)) {
            Components.replaceCardInDom(State.getModByName(name));
        }
        showCustomConfirm("Failed to install. See logs for details.", () => {});
    }
}

async function selectModsFolder() {
    const path = await API.selectFolder();
    if (path) {
        document.getElementById('mods-folder-path').value = path;
        setStatus("Scanning new folder...");
        await API.scanLocal();
        setStatus("Ready");
        
        const modsToSync = State.getMods()
            .filter(m => !State.BUILT_IN_MODS.includes(m.name))
            .map(m => m.name);
        API.syncMods(modsToSync);
        
        Components.renderMods();
    }
}

async function massAction(action) {
    const names = State.getSelectedMods();
    if (names.length === 0) return;

    const executeAction = async () => {
        setStatus(`Processing mass ${action}...`);
        for (const name of names) {
            let result;
            if (action === 'enable') result = await API.enableMod(name);
            if (action === 'disable') result = await API.disableMod(name);
            if (action === 'delete') result = await API.deleteMod(name);
            if (result && action !== 'delete') State.updateModInState(result);
        }
        if (action === 'delete') {
            await API.scanLocal();
            const modsToSync = State.getMods()
                .filter(m => !State.BUILT_IN_MODS.includes(m.name))
                .map(m => m.name);
            API.syncMods(modsToSync);
        } else {
            State.clearSelectedMods();
        }
        setStatus("Ready");
        Components.renderMods(document.getElementById('search-input').value);
    };

    if (action === 'delete') {
        showCustomConfirm(`Are you sure you want to delete ${names.length} mods?`, executeAction);
    } else {
        executeAction();
    }
}

function scrollToMod(name) {
    const el = document.getElementById(`mod-card-${name}`);
    if (el) {
        el.scrollIntoView({ behavior: "smooth", block: "center" });
        
        let isScrolling;
        const scrollHandler = () => {
            window.clearTimeout(isScrolling);
            isScrolling = setTimeout(() => {
                window.removeEventListener('scroll', scrollHandler);
                el.classList.add('pulse-border-anim');
                setTimeout(() => el.classList.remove('pulse-border-anim'), 1000);
            }, 100);
        };
        
        window.addEventListener('scroll', scrollHandler);
        setTimeout(() => {
            window.removeEventListener('scroll', scrollHandler);
            el.classList.add('pulse-border-anim');
            setTimeout(() => el.classList.remove('pulse-border-anim'), 1000);
        }, 500);

    } else {
        showCustomConfirm("Mod is not currently in the visible list (check filters).", () => {});
    }
}

async function fixDependencies(name) {
    setStatus(`Fixing dependencies for ${name}...`);
    const updatedList = await API.downloadAndInstallDependencies(name);
    setStatus("Ready");
    if (updatedList) {
        Components.renderMods(document.getElementById('search-input').value);
        
        const modsToSync = State.getMods()
            .filter(m => !State.BUILT_IN_MODS.includes(m.name))
            .map(m => m.name);
        API.syncMods(modsToSync);
    }
}

function checkUpdates() {
    showCustomConfirm("Check updates functionality will be implemented in a future version.", () => {});
}

function showCustomConfirm(message, onConfirm) {
    const modal = document.getElementById('custom-modal');
    document.getElementById('modal-message').innerText = message;
    modal.style.display = 'block';

    document.getElementById('modal-cancel').onclick = () => {
        modal.style.display = 'none';
    };
    document.getElementById('modal-confirm').onclick = () => {
        modal.style.display = 'none';
        onConfirm();
    };
}
