import * as State from './state.js';
import * as Components from './components.js';

export function createDependenciesList(mod) {
    const frag = document.createDocumentFragment();
    const title = document.createElement('h4');
    title.className = "mb8";
    title.style.color = "#e69100";
    title.textContent = "Dependencies:";
    frag.appendChild(title);

    const ul = document.createElement('ul');
    ul.className = "tpl-deps-list list-none";
    
    const deps = getModDependencies(mod);
    let hasFixable = false;

    deps.forEach(dep => {
        const depName = dep.name;
        const targetMod = State.getModByName(depName);
        const isInstalled = (targetMod && targetMod.local_data) || State.BUILT_IN_MODS.includes(depName);
        const isEnabled = targetMod && targetMod.is_enabled;

        const isConflict = dep.prefix === '!';
        const isOptional = dep.prefix === '?' || dep.prefix === '(?)';
        const depIsBuiltIn = State.BUILT_IN_MODS.includes(depName);

        let iconText, iconClass;
        if (isConflict) { iconText = '!'; iconClass = 'color-conflict'; }
        else if (isOptional) { iconText = '?'; iconClass = 'color-optional'; }
        else if (depIsBuiltIn) { iconText = ' '; iconClass = 'color-builtin'; }
        else { iconText = ' '; iconClass = 'color-installed'; }

        const tpl = document.getElementById('dependency-item-template').content.cloneNode(true);
        const li = tpl.querySelector('li');
        
        const iconEl = tpl.querySelector('.tpl-dep-icon');
        iconEl.textContent = iconText;
        iconEl.classList.add(iconClass);

        const nameEl = tpl.querySelector('.tpl-dep-name');
        nameEl.textContent = depName;
        nameEl.classList.add(iconClass);

        const statusEl = tpl.querySelector('.tpl-dep-status');
        let statusBadgeText = "";
        let statusBadgeClass = "";

        if (isConflict) {
            statusBadgeText = isInstalled && isEnabled ? '(Conflict Active!)' : '(Conflict Inactive)';
            statusBadgeClass = isInstalled && isEnabled ? 'color-conflict' : 'color-inactive';
        } else if (isOptional && !isInstalled) {
            statusBadgeText = '(Optional, Missing)';
            statusBadgeClass = 'color-optional';
        } else if (isInstalled) {
            statusBadgeText = isEnabled ? '(Installed & Enabled)' : '(Installed, Disabled)';
            statusBadgeClass = isEnabled ? 'color-enabled' : 'color-disabled';
        } else {
            statusBadgeText = '(Missing)';
            statusBadgeClass = 'color-missing';
        }
        statusEl.textContent = statusBadgeText;
        statusEl.classList.add(statusBadgeClass);

        const reqText = dep.version ? `${dep.operator || ''} ${dep.version}` : 'any';
        tpl.querySelector('.tpl-dep-req').textContent = `req: ${reqText}`;

        const actionsEl = tpl.querySelector('.tpl-dep-actions');

        if (isInstalled && depName !== 'base' && depName !== 'core') {
            const btnToggle = document.createElement('button');
            btnToggle.className = `button smaller ${isEnabled ? 'button-red' : 'button-green'}`;
            btnToggle.textContent = isEnabled ? 'Disable' : 'Enable';
            btnToggle.addEventListener('click', (e) => { 
                e.target.blur();
                if(Components.callbacks.toggleMod) Components.callbacks.toggleMod(depName, !isEnabled); 
            });
            actionsEl.appendChild(btnToggle);

            const btnFind = document.createElement('button');
            btnFind.className = 'button smaller';
            btnFind.textContent = 'Find in List';
            btnFind.addEventListener('click', () => { if(Components.callbacks.scrollToMod) Components.callbacks.scrollToMod(depName); });
            actionsEl.appendChild(btnFind);
        } else if (!isInstalled && !isConflict && !depIsBuiltIn) {
            const progressInfo = State.getDownloadProgress(depName);
            if (progressInfo) {
                // Use Progress Bar template
                const progTpl = document.getElementById('progress-bar-template').content.cloneNode(true);
                const fillEl = progTpl.querySelector('.progress-bar-fill');
                const textEl = progTpl.querySelector('.progress-text');
                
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
                actionsEl.appendChild(progTpl);
            } else {
                const btnInstall = document.createElement('button');
                btnInstall.className = 'button-green smaller';
                btnInstall.textContent = 'Install';
                btnInstall.addEventListener('click', () => { if(Components.callbacks.installAndReload) Components.callbacks.installAndReload(depName); });
                actionsEl.appendChild(btnInstall);
                hasFixable = true;
            }
        }

        if (!depIsBuiltIn) {
            const btnPortal = document.createElement('a');
            btnPortal.className = 'button smaller';
            btnPortal.href = `${State.PORTAL_BASE_URL}${depName}`;
            btnPortal.target = "_blank";
            btnPortal.textContent = 'Portal ↗';
            actionsEl.appendChild(btnPortal);
        }

        ul.appendChild(li);
    });

    frag.appendChild(ul);

    if (hasFixable) {
        const fixDiv = document.createElement('div');
        fixDiv.className = "mt8 text-right";
        const btnFix = document.createElement('button');
        btnFix.className = 'button-green-right';
        btnFix.textContent = 'Fix All Missing';
        btnFix.addEventListener('click', () => { if(Components.callbacks.fixDependencies) Components.callbacks.fixDependencies(mod.name); });
        fixDiv.appendChild(btnFix);
        frag.appendChild(fixDiv);
    }

    return frag;
}

export function getModDependencies(mod) {
    if (mod.local_data && mod.local_data.dependencies) {
        return mod.local_data.dependencies;
    }
    if (mod.remote_data && mod.remote_data.releases && mod.remote_data.releases.length > 0) {
        const latest = mod.remote_data.releases[mod.remote_data.releases.length - 1];
        if (latest.info_json && latest.info_json.dependencies) {
            return latest.info_json.dependencies;
        }
    }
    return [];
}
