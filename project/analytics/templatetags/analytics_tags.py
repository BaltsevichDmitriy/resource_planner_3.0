# analytics/templatetags/analytics_tags.py
from django import template

register = template.Library()


@register.filter
def get_item(dictionary, key):
    """Получить значение из словаря по ключу"""
    if dictionary is None:
        return None
    return dictionary.get(key)


@register.filter
def get_attr(obj, attr):
    """Получить атрибут объекта"""
    if obj is None:
        return None
    return getattr(obj, attr, None)


@register.filter
def node_id(obj):
    """Возвращает уникальный ID узла"""
    model_name = obj.__class__.__name__.lower()
    return f"{model_name}_{obj.pk}"


@register.filter
def model_name(obj):
    """Возвращает имя модели"""
    return obj.__class__.__name__


@register.filter
def has_children(node):
    """Проверяет, есть ли у узла дочерние элементы"""
    node_type = node.__class__.__name__
    
    if node_type == 'Facility':
        return hasattr(node, 'connections') and node.connections.exists()
    elif node_type == 'Connection':
        return hasattr(node, 'hardware') and node.hardware.exists()
    elif node_type == 'Hardware':
        return hasattr(node, 'cabinets') and node.cabinets.exists()
    elif node_type == 'Cabinet':
        return hasattr(node, 'parts') and node.parts.exists()
    elif node_type == 'Part':
        return hasattr(node, 'parts') and node.parts.exists()
    
    return False


@register.filter
def get_children(node):
    """Возвращает дочерние элементы для узла"""
    node_type = node.__class__.__name__
    
    if node_type == 'Facility':
        return node.connections.all()
    elif node_type == 'Connection':
        return node.hardware.all()
    elif node_type == 'Hardware':
        return node.cabinets.all()
    elif node_type == 'Cabinet':
        return node.parts.all()
    elif node_type == 'Part':
        return node.parts.all()
    
    return []