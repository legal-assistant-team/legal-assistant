import os  # Импортируем библиотеку os
import json  # Импортируем библиотеку json
from pathlib import Path  # Импортируем Path из pathlib
from ..exceptions import ArticleNotFound

def load_articles(file_path):
    """
    Получение файла по пути. Возвращает найденый json.
    Параметры:
        file_path - строковое значение пути к файлу
    """
    f = open(file_path, "r", encoding="UTF-8")
    return json.load(f)


def get_article(article_number) -> dict:
    """
    Поиск статьи по номеру. Если найдена, то возвращается словарь статьи, а если нет то исключение.
    Параметры:
        article_number - строковое значение номера статьи
    """
    result = None
    # files = os.listdir('assistant/legal/data')  # Получаем список файлов из директории. Ниже через Path
    # files_json = [f for f in files if f.endswith('.json')]  # List comprehensions. Формируется список из файлов в формате .json
    data_dir = Path(__file__).parent/"data"
    files_json = data_dir.glob("*.json")
    for file in files_json:
        # Перебираем все файлы
        # file_path = 'assistant/legal/data/' + file  # Полный путь к файлу от корня проекта
        file_json = load_articles(file)  # Получение словаря json по полному пути
        for article in file_json:
            # Перебираем статьи из файла
            if article["article"] == article_number:
                # Если номер статьи соответствует номеру поиска
                result = article
    if result is not None:
        # Если результат найден,возвращаем словарь статьи
        return result
    else:
        # Если результат не найден, вызываем исключение
        raise ArticleNotFound(f"Статья с номером {article_number} не найдена в базе данных!")

if __name__ == '__main__':
    try:
        article = get_article("450.1")
        print(article)
    except ArticleNotFound as e:
        print(f"Ошибка: {e}")
