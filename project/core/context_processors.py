from django.urls import resolve


def secondary_menu(request):
    """Контекстный процессор для вторичного меню"""
    path = request.path
    app_name = getattr(request.resolver_match, 'app_name', '')
    secondary_menu = []
    
    # Раздел Оборудование
    if app_name == 'hardware' or path.startswith('/hardware/'):
        secondary_menu = [
            {'name': 'Объекты', 'url': '/hardware/hardware/', 'icon': '🏭', 'active': path == '/hardware/'},
            {'name': 'Запчасти', 'url': '/hardware/components/', 'icon': '🔩', 'active': '/components/' in path},
        ]
    
    # Раздел Склад
    elif app_name == 'warehouse' or path.startswith('/warehouse/'):
        secondary_menu = [
            {'name': 'Места хранения', 'url': '/warehouse/storage/', 'icon': '📦', 'active': '/storage/' in path},
            {'name': 'Материалы', 'url': '/warehouse/material/', 'icon': '🧱', 'active': '/material/' in path},
            {'name': 'Инструменты', 'url': '/warehouse/instrument/', 'icon': '🔧', 'active': '/instrument/' in path},
        ]
    
    # Раздел Дефекты
    elif app_name == 'defects' or path.startswith('/defects/'):
        secondary_menu = [
            {'name': 'Журнал', 'url': '/defects/', 'icon': '📋', 'active': path == '/defects/'},
            {'name': 'Статистика', 'url': '/defects/statistics/', 'icon': '📊', 'active': path == '/defects/statistics/'},
        ]
    
    # Раздел Документы
    elif app_name == 'docs' or path.startswith('/docs/'):
        secondary_menu = [
            {'name': 'Протоколы ТО', 'url': '/docs/protocols/', 'icon': '📄', 'active': '/protocols/' in path},
        ]
    
    # Раздел Аналитика
    elif app_name == 'analytics' or path.startswith('/analytics/'):
        secondary_menu = [
            {'name': 'Конструктор', 'url': '/analytics/', 'icon': '🔧', 'active': path == '/analytics/'},
            {'name': 'Мои наборы', 'url': '/analytics/analysis/', 'icon': '📁', 'active': path == '/analytics/analysis/'},
        ]
        # if '/analysis/' in path:
        #     secondary_menu.insert(0, {'name': '← Назад', 'url': '/analytics/', 'icon': '↩️', 'active': False})
    
    # Help
    elif app_name == 'help' or path.startswith('/help/'):
        secondary_menu = [
            {'name': 'Документация', 'url': '/help/', 'icon': '📚', 'active': path == '/help/'},
            {'name': 'ToDo', 'url': '/help/todo/', 'icon': '📋', 'active': '/help/todo/' in path},
        ]

    # Главная страница
    elif path == '/' or path == '/index/':
        secondary_menu = [
            {'name': 'Главная', 'url': '/', 'icon': '🏠', 'active': True},
        ]
    
    if not secondary_menu:
        return {'secondary_menu': None}
    return {'secondary_menu': secondary_menu}