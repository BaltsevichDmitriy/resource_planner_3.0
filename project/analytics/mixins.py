
from hardware.models import Facility, Connection, Hardware, Cabinet, Part, Component

class TreeNodeMixin:
    """
    Миксин для работы с узлами дерева и чекбоксами
    """
    
    def get_node_id(self, obj):
        """
        Генерирует уникальный ID для узла дерева
        """
        model_name = obj.__class__.__name__.lower()
        return f"{model_name}_{obj.pk}"
    
    def get_node_type(self, obj):
        """
        Возвращает тип узла для JS обработчиков
        """
        return obj.__class__.__name__.lower()
    
    def get_display_name(self, obj):
        """
        Форматирует отображаемое имя узла
        """
        if isinstance(obj, Facility):
            return obj.name
        elif isinstance(obj, Connection):
            return f"🔌 {obj.name or 'Связь ' + str(obj.pk)}"
        elif isinstance(obj, Hardware):
            return f"🖥️ {obj.name or 'Оборудование ' + str(obj.pk)}"
        elif isinstance(obj, Cabinet):
            return f"🗄️ {obj.name or 'Шкаф ' + str(obj.pk)}"
        elif isinstance(obj, Part):
            return f"🔧 {obj.name or 'Часть ' + str(obj.pk)}"
        elif isinstance(obj, Component):
            return f"⚙️ {obj.name}"
        return str(obj)
    
    def get_additional_info(self, obj):
        """
        Дополнительная информация для отображения рядом с узлом
        """
        if isinstance(obj, Component):
            manufacturer = obj.manufacturer.name if obj.manufacturer else '—'
            return f"({manufacturer})"
        return ""