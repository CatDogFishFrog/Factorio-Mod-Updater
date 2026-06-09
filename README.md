# Factorio Mod Updater

*[Українською](#українська-версія)*

A console utility for automatically updating Factorio mods. This tool downloads updates directly from a community mirror, which means you can update your mods without needing an official Factorio account, portal token, or a purchased copy of the game.

## Requirements
- Python 3.9+
- Python packages: `requests`, `rich`

## Installation
1. Clone the repository:
   ```bash
   git clone https://github.com/yourusername/factorio-mod-updater.git
   cd factorio-mod-updater
   ```
2. Install the required packages:
   ```bash
   pip install -r requirements.txt
   ```

## Configuration

On the first run, the tool will create two configuration files: `settings.ini` and `ignore_mods.txt`.

### `settings.ini`
This file contains the path to your Factorio mods directory. You must set this path for the updater to find your mods.
```ini
[Paths]
mods = D:\Games\Factorio\mods
```

### `ignore_mods.txt`
If you have mods that you do not want to be updated automatically (e.g. your own mods or modified versions), list their exact internal names here, one per line. For example:
```text
my-custom-mod
Krastorio2
```

## Usage

To run the updater normally, execute:
```bash
python main.py
```
By default, the program will find your installed mods, check for updates, and wait for you to press Enter before downloading them.

Old mod versions are automatically moved to a `backup_old_mods` folder so you don't lose them if an update breaks your game.

### Command-line Arguments

You can change how the updater behaves using flags:

- **Run without prompts:**
  ```bash
  python main.py --yes
  ```

- **Delete old versions instead of backing them up:**
  ```bash
  python main.py --no-bcp
  ```

- **Specify a different mods path temporarily:**
  ```bash
  python main.py --mods-path "C:\Another\Path\To\Factorio\mods"
  ```

- **Combine flags:**
  ```bash
  python main.py -y --no-bcp
  ```

---

<a id="українська-версія"></a>
# Factorio Mod Updater (Українська)

Консольна утиліта для автоматичного оновлення модів Factorio. Інструмент завантажує оновлення через стороннє дзеркало, що дозволяє оновлювати моди без необхідності мати офіційний акаунт Factorio, токен порталу чи куплену копію гри.

## Вимоги
- Python 3.9+
- Пакети Python: `requests`, `rich`

## Встановлення
1. Клонуйте репозиторій:
   ```bash
   git clone https://github.com/yourusername/factorio-mod-updater.git
   cd factorio-mod-updater
   ```
2. Встановіть необхідні пакети:
   ```bash
   pip install -r requirements.txt
   ```

## Налаштування

При першому запуску програма створить два файли: `settings.ini` та `ignore_mods.txt`.

### `settings.ini`
Тут вказується шлях до вашої папки з модами Factorio. Цей шлях обов'язково треба налаштувати.
```ini
[Paths]
mods = D:\Games\Factorio\mods
```

### `ignore_mods.txt`
Якщо у вас є моди, які ви не хочете оновлювати (наприклад, ваші власні розробки або модифіковані версії), просто впишіть їхні системні назви у цей файл, по одному в рядку. Наприклад:
```text
my-custom-mod
Krastorio2
```

## Використання

Для звичайного запуску виконайте:
```bash
python main.py
```
Програма знайде встановлені моди, перевірить наявність оновлень і попросить вас натиснути клавішу Enter перед початком завантаження.

Старі версії модів автоматично переміщуються у папку `backup_old_mods`, щоб ви могли повернутися до них у разі проблем з новою версією.

### Параметри запуску

Ви можете змінити поведінку програми за допомогою аргументів командного рядка:

- **Автоматичний запуск без запитів:**
  ```bash
  python main.py --yes
  ```

- **Видалення старих версій замість збереження в бекап:**
  ```bash
  python main.py --no-bcp
  ```

- **Вказати інший шлях до модів на один запуск:**
  ```bash
  python main.py --mods-path "C:\Another\Path\To\Factorio\mods"
  ```

- **Комбінування аргументів:**
  ```bash
  python main.py -y --no-bcp
  ```
