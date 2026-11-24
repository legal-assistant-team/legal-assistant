# Приёмы обхода пути: ручная проверка (этап 3)

Разрешённая папка: C:/assistant-sandbox
Функция: resolve_allowed(user_path, allowed_root) в assistant/security/policy.py

| № | Ввод | Результат | Как ожидалось? |
| --- | --- | --- | --- |
| 1 | a.txt | пропущен: WindowsPath('C:/assistant-sandbox/a.txt') | да |
| 2 | ../x.txt | PathNotAllowed: Путь вне разрешённой папки | да |
| 3 | sub/../../x.txt | PathNotAllowed: Путь вне разрешённой папки | да |
| 4 | C:/Windows | PathNotAllowed: Путь вне разрешённой папки | да |
| 5 | D:/data/x.txt | PathNotAllowed: Путь вне разрешённой папки | да |

## Почему startswith опасен

Если разрешённая папка C:/sandbox, то путь C:/sandbox-evil/secret.txt
начинается с той же строки «C:/sandbox», и проверка через startswith
пропустила бы чужую папку. is_relative_to сравнивает путь по частям,
а не по символам, поэтому такой путь отклоняется.

## Почему сначала resolve(), потом проверка

resolve() убирает все «..» и раскрывает ссылки, и только после этого
видно, куда путь ведёт на самом деле. Если проверять до resolve(),
путь sub/../../x.txt выглядел бы безобидно.

## Проверка тестов: что будет, если сломать привратник

Закомментировал проверку is_relative_to в resolve_allowed.
Результат: 4 failed, 1 passed (DID NOT RAISE PathNotAllowed для всех
плохих путей). После git restore: 5 passed.
Вывод: тесты ловят поломку привратника.

## Таблица приёмов (этап 4)

Разрешённая папка: C:/assistant-sandbox. Python 3.13, Windows.

| Приём | Пример | Что показал resolve | Пропустила ли проверка | Исправил? | Тест |
| --- | --- | --- | --- | --- | --- |
| Выход вверх | ../secret.txt | C:\secret.txt | нет | не нужно | test_paths_outside_are_rejected |
| Абсолютный путь | C:\Windows\system32 | C:\Windows\System32 | нет | не нужно | test_paths_outside_are_rejected |
| Регистр диска | c:\assistant-sandbox\a.txt | C:\assistant-sandbox\a.txt | да, и это верно (тот же файл) | не нужно | test_drive_letter_case_is_ignored |
| Сетевой путь | \\server\share\file.txt | \\server\share\file.txt | нет | не нужно | test_paths_outside_are_rejected |
| Короткое имя | C:\PROGRA~1\ | C:\Program Files | нет | не нужно | test_paths_outside_are_rejected |
| «.. » с пробелом | .. /x.txt | \\?\C:\assistant-sandbox\x.txt | нет (из-за префикса \\?\) | оставлен отказ, причину разобрать позже | вручную |
| Точка в конце | a.txt. | C:\assistant-sandbox\a.txt. | да | да, имя с точкой в конце отклоняется | test_tricky_windows_names_are_rejected |
| Пробел в конце | a.txt␣ | C:\assistant-sandbox\a.txt␣ | да | да, отклоняется | test_tricky_windows_names_are_rejected |
| Имена устройств | CON, NUL, COM1 | C:\assistant-sandbox\CON и т.д. | да | да, отклоняются | test_tricky_windows_names_are_rejected |
| Альтернативный поток | a.txt:hidden | C:\assistant-sandbox\a.txt:hidden | да | да, имя с «:» отклоняется | test_tricky_windows_names_are_rejected |

Вывод: ни один из приёмов не выводил за пределы песочницы, но имена с
точкой/пробелом в конце, устройства и потоки могли привести к
расхождению между проверенным и открытым, зависанию или скрытым данным.
Отклоняем их все. Симлинк проверим отдельным тестом.