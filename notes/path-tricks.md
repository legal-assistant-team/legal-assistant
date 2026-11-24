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