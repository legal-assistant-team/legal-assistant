class PolicyError(Exception):
    """Базовая ошибка привратника."""
    
class PathNotAllowed(PolicyError):
    """Путь выходит за пределы разрешённой папки."""

class ActionDenied(PolicyError):
    """Действие запрещено или человек отказал."""

class ArticleNotFound(Exception):
    """Статья не найдена в базе данных!"""

class ArticleEmpty(Exception):
    """Статья не указана!"""