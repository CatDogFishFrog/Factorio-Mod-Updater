# Factorio Mod Manager API Reference

Бібліотека `factorio_mod_manager` є інструментом для взаємодії з модами гри Factorio. Вона дозволяє сканувати локальні моди, отримувати дані з офіційного порталу модів, завантажувати нові версії та керувати залежностями. 

**Єдина точка взаємодії** для всіх операцій — клас `ModManager`. Всі інші внутрішні класи та сканери повністю інкапсульовані та використовуються ним "під капотом".

---

## 1. Ініціалізація `ModManager`

Для початку роботи створіть екземпляр `ModManager`. Під час ініціалізації відбувається базова підготовка, але сканування файлів не запускається.

```python
from factorio_mod_manager.manager import ModManager

manager = ModManager(
    mods_dir="D:/Games/Factorio/mods",  # Шлях до вашої теки з модами
    factorio_version="2.0",             # Версія гри для перевірки сумісності
    no_backup=False                     # Чи видаляти старі версії модів безвозворотно (False створює backup)
)
```

---

## 2. Основні Методи

### `scan_local_mods()` -> `List[ModData]`
Сканує вказану теку `mods_dir` на наявність локальних архівів модів (`.zip`) та зчитує статус увімкнення з файлу `mod-list.json`. Оновлює внутрішній стан менеджера та повертає список розпізнаних модів.

```python
local_mods = manager.scan_local_mods()
print(f"Знайдено {len(local_mods)} модів.")
```

### `get_mod(mod_name: str)` -> `Optional[ModData]`
Отримує об'єкт моду за його назвою. Мод повинен бути попередньо знайдений під час сканування (навіть якщо він ще не встановлений, а просто присутній у `mod-list.json`).

```python
mod = manager.get_mod("base")
if mod and mod.is_installed:
    print(f"Версія бази: {mod.local_data.version}")
```

### `fetch_remote_data(mod_name: str)` -> `bool`
Завантажує детальну інформацію про мод з офіційного API Factorio Portal і додає ці дані до властивості `remote_data` у `ModData`.

```python
if manager.fetch_remote_data("space-exploration"):
    latest = manager.get_mod("space-exploration").get_latest_remote_release()
    print(f"Остання версія: {latest.version}")
```

### `fetch_all_remote_data()` -> `None`
Багатопотоково завантажує дані для всіх локально знайдених модів (що були завантажені у `scan_local_mods`).

### `enable_mod(mod_name: str)` -> `bool` / `disable_mod(mod_name: str)` -> `bool`
Вмикає або вимикає мод (відповідно оновлюється `mod-list.json`).

```python
manager.enable_mod("space-age")
manager.disable_mod("some-old-mod")
```

### `delete_mod(mod_name: str)` -> `bool`
Видаляє ZIP-архів моду, вимикає його у `mod-list.json` та очищує `local_data`.

### `install_release(mod_name: str, release: Release)` -> `str`
Завантажує та встановлює вказаний `Release`. Мод буде автоматично увімкнено у `mod-list.json`, а старі версії будуть видалені або перенесені в бекап (залежить від налаштувань). Повертає шлях до збереженого `.zip` файлу.

```python
mod = manager.get_mod("beautiful_bridge_railway")
if manager.fetch_remote_data(mod.name):
    latest = mod.get_latest_remote_release()
    manager.install_release(mod.name, latest)
```

### `check_dependencies(mod_name: str)` -> `dict`
Аналізує поточні встановлені локальні моди та перевіряє, чи задоволені залежності для конкретного моду. Повертає словник зі списками `missing` (відсутні) та `conflicts` (несумісні версії або конфліктуючі моди).

```python
status = manager.check_dependencies("space-exploration")
if status["missing"]:
    print("Не вистачає наступних модів:")
    for dep in status["missing"]:
        print(f"- {dep.name}")
```

### `download_and_install_dependencies(mod_name: str)` -> `None`
Автоматично, рекурсивно перевіряє відсутні залежності моду та скачує останні доступні релізи з порталу Factorio. Всі завантажені залежності автоматично вмикаються.

---

## 3. Моделі Даних

Клас `ModData` є основною структурою:
- `name`: Назва моду.
- `is_enabled`: Чи активований мод у `mod-list.json`.
- `local_data: ModLocalData`: Інформація, прочитана з локального `info.json` всередині zip-архіву. Містить `version`, `archive_path`, `factorio_version` та `dependencies`.
- `remote_data: ModRemoteData`: Інформація з офіційного API Factorio. Містить деталі про автора, статистику, та список `releases`.

---

## 4. Логування та Винятки

Бібліотека використовує `loguru` для детального телеметричного логування. 
- Локальні події (успіхи, виконання, HTTP запити, розміри чанків) зберігаються у теку `logs/factorio_mod_manager.log`.
- Критичні помилки та попередження виводяться у консоль.
- Очікувані помилки викликають власні винятки:
  - `FactorioModManagerError` (базова)
  - `DownloadError`
  - `EmptyFileError`
  - `ModProcessingError`

*(Див. `factorio_mod_manager.exceptions` для деталей).*
