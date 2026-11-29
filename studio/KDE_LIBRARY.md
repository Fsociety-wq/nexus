# Добірка KDE: аналіз сумісності

Перевірено 28 листопада 2026. Це кураторська добірка поширених родин оформлення, без заяви про охоплення всіх тем або рейтинг популярності. Перевірялися README, формат глобального пакета та команди інсталятора у першоджерелах. Наявність metadata.json не гарантує сумісність кожної декорації, віджета або версії Qt.

| Родина | Першоджерело | Висновок |
| --- | --- | --- |
| Catppuccin KDE | [catppuccin/kde](https://github.com/catppuccin/kde) | Є адаптер майстра; залежності й варіант перевіряються до застосування. |
| WhiteSur KDE | [vinceliuice/WhiteSur-kde](https://github.com/vinceliuice/WhiteSur-kde) | Є адаптер майстра; залежності й варіант перевіряються до застосування. |
| Orchis KDE | [vinceliuice/Orchis-kde](https://github.com/vinceliuice/Orchis-kde) | Є адаптер майстра; залежності й варіант перевіряються до застосування. |
| Layan KDE | [vinceliuice/Layan-kde](https://github.com/vinceliuice/Layan-kde) | Є адаптер майстра; залежності й варіант перевіряються до застосування. |
| Fluent KDE | [vinceliuice/Fluent-kde](https://github.com/vinceliuice/Fluent-kde) | metadata.json містить категорію Global Themes (Plasma 6). |
| Colloid KDE | [vinceliuice/Colloid-kde](https://github.com/vinceliuice/Colloid-kde) | Глобальний пакет має сучасний metadata.json; сумісність окремих компонентів перевіряється під час встановлення. |
| MacTahoe KDE Theme | [vinceliuice/MacTahoe-kde](https://github.com/vinceliuice/MacTahoe-kde) | metadata.json явно позначає Global Themes (Plasma 6). |
| Lavanda KDE | [vinceliuice/Lavanda-kde](https://github.com/vinceliuice/Lavanda-kde) | metadata.json явно позначає Global Themes (Plasma 6). |
| Sweet · класична версія | [EliverLara/Sweet-kde](https://github.com/EliverLara/Sweet-kde) | Корінь репозиторію містить metadata.desktop без metadata.json. Автоматичне застосування як теми Plasma 6 вимкнене. |
| Nordic · класична версія | [EliverLara/Nordic-kde](https://github.com/EliverLara/Nordic-kde) | Корінь репозиторію містить metadata.desktop без metadata.json. Для Plasma 6 потрібен сумісний порт. |
| Materia KDE · Plasma 5 | [PapirusDevelopmentTeam/materia-kde](https://github.com/PapirusDevelopmentTeam/materia-kde) | README прямо описує Plasma 5. Автоматичне застосування до Plasma 6 вимкнене. |
| Monterey KDE · перевір сумісність | [vinceliuice/Monterey-kde](https://github.com/vinceliuice/Monterey-kde) | Очікуваний сучасний metadata.json глобального пакета не знайдений. Лише каталог та інструкція автора. |

Для Fluent перевірено ідентифікатори `.Fluent-light`/`.Fluent-dark`, Colloid — `.Colloid-light`/`.Colloid-dark`, MacTahoe — `.MacTahoe-Light`/`.MacTahoe-Dark`, Lavanda — `.Lavanda-Light`/`.Lavanda-Dark` із префіксом `com.github.vinceliuice`. Пакети шукаються в `plasma/look-and-feel`. Якщо автор змінить структуру, майстер зупинить підготовку плану замість запуску іншого скрипту. Для цих родин установлюються також компоненти Kvantum, після чого застосовується штатний глобальний пакет Plasma.

Класичні Sweet/Nordic мають metadata.desktop у перевіреному джерелі; це не твердження про відсутність інших портів Plasma 6. Для Monterey не знайдено очікуваного сучасного пакета, тому підтримка автоматичного застосування не заявлена.

## Набори іконок

- [Papirus](https://github.com/PapirusDevelopmentTeam/papirus-icon-theme): `Papirus` / `Papirus-Dark`. Незалежний набір іконок. Потрібні базові теми, перелічені автором; відсутні іконки можуть братися з Inherits.
- [Tela](https://github.com/vinceliuice/Tela-icon-theme): `Tela` / `Tela-dark`. Незалежний набір іконок. Потрібні базові теми, перелічені автором; відсутні іконки можуть братися з Inherits.
- [Tela Circle](https://github.com/vinceliuice/Tela-circle-icon-theme): `Tela-circle` / `Tela-circle-dark`. Незалежний набір іконок. Потрібні базові теми, перелічені автором; відсутні іконки можуть братися з Inherits.
- [Colloid Icons](https://github.com/vinceliuice/Colloid-icon-theme): `Colloid` / `Colloid-dark`. Незалежний набір іконок. Потрібні базові теми, перелічені автором; відсутні іконки можуть братися з Inherits.
- [Fluent Icons](https://github.com/vinceliuice/Fluent-icon-theme): `Fluent` / `Fluent-dark`. Незалежний набір іконок. Потрібні базові теми, перелічені автором; відсутні іконки можуть братися з Inherits.
- [WhiteSur Icons](https://github.com/vinceliuice/WhiteSur-icon-theme): `WhiteSur` / `WhiteSur-dark`. Незалежний набір іконок. Потрібні базові теми, перелічені автором; відсутні іконки можуть братися з Inherits.

Papirus установлюється через авторський Makefile із PREFIX у `~/.local`; інші набори — через авторський install.sh із типовим користувацьким каталогом. Застосування виконує kwriteconfig6, потім надсилається стандартний сигнал KDE iconChanged. Після завершення майстер перевіряє `Icons/Theme` у kdeglobals. Це перевірка активного налаштування, а не повноти кожної іконки у всіх програмах.

## Шрифти

- [JetBrains Mono](https://github.com/JetBrains/JetBrainsMono): пакет Arch `ttf-jetbrains-mono`.
- [Fira Code](https://github.com/tonsky/FiraCode): пакет Arch `ttf-fira-code`.
- [Inter](https://github.com/rsms/inter): пакет Arch `inter-font`.
- [Source Code Pro](https://github.com/adobe-fonts/source-code-pro): пакет Arch `adobe-source-code-pro-fonts`.
- [IBM Plex Sans](https://github.com/IBM/plex): пакет Arch `ttf-ibm-plex`.
- [Iosevka](https://github.com/be5invis/Iosevka): пакет Arch `ttc-iosevka`.
- [Noto Sans](https://github.com/notofonts/notofonts.github.io): пакет Arch `noto-fonts`.
- [JetBrainsMono Nerd Font](https://github.com/ryanoasis/nerd-fonts): пакет Arch `ttf-jetbrains-mono-nerd`.

Назви пакетів перевірено через pacman -Si. Наявність пакета залежить від налаштованих репозиторіїв і може змінитися. Попередній перегляд використовує встановлені шрифти; для українських літер перевіряються їхні кодові точки у QRawFont, а системний запасний шрифт може доповнювати відсутні символи.

## Анімації та сповіщення KDE

18 кандидатів походять зі стандартних ефектів KWin. Програма опитує listOfEffects/loadedEffects поточної сесії через D-Bus і не обіцяє їх наявність на кожному комп’ютері. Готові поєднання керують лише доступними ефектами. Для повернення зберігаються початкові значення kwinrc та початковий стан завантаження.

Першоджерела сповіщень: [KIconLoader](https://github.com/KDE/kiconthemes/blob/master/src/kiconloader.cpp) (`/KIconLoader`, `org.kde.KIconLoader`, `iconChanged`) та [модуль шрифтів Plasma](https://github.com/KDE/plasma-workspace/blob/master/kcms/fonts/fonts.cpp) (`/KDEPlatformTheme`, `org.kde.KDEPlatformTheme`, `refreshFonts`). Глобальна тема застосовується штатним plasma-apply-lookandfeel.

Тести ізольовано перевіряють запис і повернення параметрів, відсутній композитор, повторне застосування ефектів, відхилення недоступних ефектів, успадкування іконок та імпорт із резервною копією. Масове встановлення всіх сторонніх тем у живу користувацьку сесію не виконувалося.
