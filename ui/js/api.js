import { setMods, addActiveFetch } from './state.js';

export async function initConfig() {
    return await eel.get_initial_config()();
}

export async function scanLocal() {
    const mods = await eel.scan_local_mods()();
    setMods(mods);
}

export function syncMods(names) {
    //Triggers background sync for specified mod names. Marks them as fetching
    names.forEach(n => addActiveFetch(n));
    eel.sync_mods_background(names)();
}

export function syncAllMods() {
    // Triggers background sync for all non-built-in mods
    eel.sync_mods_background(null)();
}

export async function enableMod(name) {
    return await eel.enable_mod_async(name)();
}

export async function disableMod(name) {
    return await eel.disable_mod_async(name)();
}

export async function deleteMod(name) {
    return await eel.delete_mod_async(name)();
}

export async function installLatestRelease(name) {
    return await eel.install_latest_release(name)();
}

export async function installSpecificRelease(name, version) {
    return await eel.install_specific_release(name, version)();
}

export async function downloadAndInstallDependencies(name) {
    const updatedList = await eel.download_and_install_dependencies_async(name)();
    if (updatedList) {
        setMods(updatedList);
    }
    return updatedList;
}

export async function selectFolder() {
    return await eel.select_folder()();
}
