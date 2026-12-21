import sys  # Импортируем библиотеку
from .articles import get_article  # Импортируем функцию поиска из файла articles
from ..exceptions import ArticleNotFound, ArticleEmpty  # Импортируем исключение из файла exceptions

def process():
    try:
        if len(sys.argv) == 1:
            # Если результат не найден, вызываем исключение
            raise ArticleEmpty(f"Не указан номер статьи!")
        article_number = sys.argv[1]  # Принимаем первый аргумент из командной строки (расчитывает, что это её номер!!!)
        article = get_article(article_number)  # Получаем результат из функцию поиска по номеру 
        print(article)  # Распечатываем результат в консоли
    except ArticleNotFound as e:
        print(f"Ошибка: {e}")  # Если статья не найдена по номеру - распечатываем ошибку
    except ArticleEmpty as e:
        print(f"Ошибка: {e}")  # Если статья не указана при запуске - распечатываем ошибку
    except Exception as ex:
        print(f"Ошибка: {ex}")  # Распечатываем любую другую ошибку

if __name__ == '__main__':
    process()  # Запускаем функцию с логикой поиска