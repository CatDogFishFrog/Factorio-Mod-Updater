import * as State from './state.js';
import * as Components from './components.js';
import { createDependenciesList, getModDependencies } from './components_deps.js';

export function createModCard(mod) {
    const tpl = document.getElementById('mod-card-template').content.cloneNode(true);
    const card = tpl.querySelector('.mod-card');
    card.id = `mod-card-${mod.name}`;

    const isBuiltIn = State.BUILT_IN_MODS.includes(mod.name);
    const isUntoggleable = mod.name === 'base' || mod.name === 'core';

    let title = mod.name;
    let author = "Unknown";
    let desc = "";
    let remoteVersion = null;
    let thumbnailUrl = 'img/mod-placeholder.svg';

    if (mod.remote_data) {
        title = mod.remote_data.title || title;
        author = mod.remote_data.owner || author;
        desc = mod.remote_data.summary || "";
        if (mod.remote_data.releases && mod.remote_data.releases.length > 0) {
            remoteVersion = mod.remote_data.releases[mod.remote_data.releases.length - 1].version;
        }
        if (mod.remote_data.thumbnail) {
            let url = mod.remote_data.thumbnail;
            thumbnailUrl = url.startsWith('http') ? url : State.THUMBNAIL_CDN + url;
        }
    }

    const statusColorClass = mod.is_enabled ? "color-enabled" : "color-disabled";
    const statusText = mod.is_enabled ? "Enabled" : "Disabled";
    const localVersion = isBuiltIn ? 'Built-in' : (mod.local_data ? `v${mod.local_data.version}` : 'Not installed');
    const displayTitle = isBuiltIn ? mod.name : title;
    
    // Remote status (Sync Tag)
    const isFetching = State.isFetching(mod.name);
    const syncContainer = tpl.querySelector('.tpl-sync-container');
    
    if (!isBuiltIn) {
        const syncTpl = document.getElementById('sync-tag-template').content.cloneNode(true);
        const tag = syncTpl.querySelector('.tag-sync-base');
        
        if (isFetching) {
            tag.classList.add('tag-sync-syncing');
            const spinner = document.createElement('div');
            spinner.className = 'spinner-small';
            tag.appendChild(spinner);
            tag.appendChild(document.createTextNode('Syncing...'));
        } else if (!mod.remote_data) {
            tag.classList.add('tag-sync-not');
            tag.textContent = 'Not synced';
        } else {
            tag.classList.add('tag-sync-synced');
            tag.textContent = 'Synced';
        }
        
        tag.addEventListener('click', () => {
            if (!State.isFetching(mod.name)) {
                if (Components.callbacks.forceSync) Components.callbacks.forceSync(mod.name);
            }
        });
        
        syncContainer.appendChild(tag);
    }

    // Assign text content
    tpl.querySelector('.tpl-thumbnail').src = thumbnailUrl;
    tpl.querySelector('.tpl-display-title').textContent = displayTitle;
    tpl.querySelector('.mod-author').textContent = `by ${author} | internal name: ${mod.name}`;
    tpl.querySelector('.tpl-description').textContent = desc;
    
    const statusEl = tpl.querySelector('.tpl-status-text');
    statusEl.textContent = statusText;
    statusEl.classList.add(statusColorClass);
    
    tpl.querySelector('.tpl-local-version').textContent = `Local: ${localVersion}`;
    if (remoteVersion && !isBuiltIn) {
        tpl.querySelector('.tpl-remote-version').textContent = `Latest: v${remoteVersion}`;
    }

    // Checkbox (now used only for mass selection)
    const cbContainer = tpl.querySelector('.tpl-checkbox-container');
    if (isUntoggleable) {
        cbContainer.textContent = '';
    } else {
        const cb = cbContainer.querySelector('input');
        cb.setAttribute('data-name', mod.name);
        cb.checked = State.isModSelected(mod.name);
        cb.addEventListener('change', (e) => {
            State.toggleModSelection(mod.name, e.target.checked);
        });
    }

    // Progress Bar (if installing/updating)
    const progContainer = tpl.querySelector('.tpl-card-progress');
    if (State.isInstalling(mod.name)) {
        progContainer.classList.remove('d-none');
        const progressInfo = State.getDownloadProgress(mod.name);
        if (progressInfo) {
            const fillEl = progContainer.querySelector('.card-progress-bar-fill');
            const textEl = progContainer.querySelector('.card-progress-text');
            let pct = 0;
            let text = "Starting...";
            if (progressInfo.total > 0) {
                pct = Math.round((progressInfo.downloaded / progressInfo.total) * 100);
                const mb = (progressInfo.downloaded / 1024 / 1024).toFixed(1);
                const totMb = (progressInfo.total / 1024 / 1024).toFixed(1);
                text = `${pct}% (${mb}/${totMb} MB)`;
            } else if (progressInfo.downloaded > 0) {
                const mb = (progressInfo.downloaded / 1024 / 1024).toFixed(1);
                text = `Downloading... ${mb} MB`;
            }
            fillEl.style.width = `${pct}%`;
            textEl.textContent = text;
        }
    }

    // Actions
    const actionsContainer = tpl.querySelector('.tpl-actions');
    const deps = getModDependencies(mod).filter(d => d.name !== 'base');
    const hasDeps = deps.length > 0;

    if (!isUntoggleable) {
        const toggleBtn = document.createElement('button');
        toggleBtn.className = `button ${mod.is_enabled ? 'button-red' : 'button-green'}`;
        toggleBtn.textContent = mod.is_enabled ? 'Disable' : 'Enable';
        toggleBtn.disabled = State.isInstalling(mod.name);
        toggleBtn.addEventListener('click', (e) => {
            e.target.blur();
            if(Components.callbacks.toggleMod) Components.callbacks.toggleMod(mod.name, !mod.is_enabled);
        });
        actionsContainer.appendChild(toggleBtn);
    }

    if (hasDeps) {
        const depsBtn = document.createElement('button');
        depsBtn.className = 'button';
        depsBtn.textContent = 'Dependencies';
        depsBtn.addEventListener('click', (e) => {
            e.target.blur();
            const panel = card.querySelector('.tpl-deps-container');
            const isExpanded = State.togglePanel(mod.name);
            if (isExpanded) {
                panel.classList.remove('d-none');
                Components.replaceDepPanelInDom(mod.name);
            } else {
                panel.classList.add('d-none');
            }
        });
        actionsContainer.appendChild(depsBtn);
    }

    if (!isBuiltIn) {
        const deleteBtn = document.createElement('button');
        deleteBtn.className = 'button-red';
        deleteBtn.textContent = 'Delete';
        deleteBtn.disabled = State.isInstalling(mod.name);
        deleteBtn.addEventListener('click', () => { if(Components.callbacks.deleteMod) Components.callbacks.deleteMod(mod.name); });
        actionsContainer.appendChild(deleteBtn);

        // Version Selector Dropdown
        if (mod.remote_data && mod.remote_data.releases && mod.remote_data.releases.length > 0) {
            const select = document.createElement('select');
            select.className = 'version-selector';
            select.disabled = State.isInstalling(mod.name);
            
            // Reverse so newest is first
            const releases = [...mod.remote_data.releases].reverse();
            let hasCurrentLocally = false;
            
            releases.forEach(rel => {
                const opt = document.createElement('option');
                opt.value = rel.version;
                let text = `v${rel.version}`;
                if (mod.local_data && mod.local_data.version === rel.version) {
                    text += " (installed)";
                    opt.selected = true;
                    hasCurrentLocally = true;
                }
                opt.textContent = text;
                select.appendChild(opt);
            });
            
            actionsContainer.appendChild(select);

            // Install specific version button (only shown if selected version is not installed)
            const installVerBtn = document.createElement('button');
            installVerBtn.className = 'button-green-right d-none';
            installVerBtn.disabled = State.isInstalling(mod.name);
            
            select.addEventListener('change', () => {
                const selectedVer = select.value;
                const isCurrentlyInstalled = mod.local_data && mod.local_data.version === selectedVer;
                
                if (isCurrentlyInstalled) {
                    installVerBtn.classList.add('d-none');
                } else {
                    installVerBtn.textContent = `Install v${selectedVer}`;
                    installVerBtn.classList.remove('d-none');
                }
            });

            installVerBtn.addEventListener('click', () => {
                if(Components.callbacks.installSpecificRelease) {
                    Components.callbacks.installSpecificRelease(mod.name, select.value);
                }
            });
            
            // Initial check: if nothing is installed, show install for the newest
            if (!mod.local_data) {
                select.selectedIndex = 0; // The newest
                installVerBtn.textContent = `Install v${select.value}`;
                installVerBtn.classList.remove('d-none');
            }

            actionsContainer.appendChild(installVerBtn);
        }

        const portalBtn = document.createElement('a');
        portalBtn.className = 'button';
        portalBtn.href = `${State.PORTAL_BASE_URL}${mod.name}`;
        portalBtn.target = "_blank";
        portalBtn.textContent = 'Portal ↗';
        actionsContainer.appendChild(portalBtn);
    }

    // Dependencies Panel
    const depsPanel = tpl.querySelector('.tpl-deps-container');
    depsPanel.id = `deps-${mod.name}`;
    if (State.isPanelExpanded(mod.name)) {
        depsPanel.classList.remove('d-none');
        while(depsPanel.firstChild) depsPanel.removeChild(depsPanel.firstChild);
        depsPanel.appendChild(createDependenciesList(mod));
    }

    return card;
}

