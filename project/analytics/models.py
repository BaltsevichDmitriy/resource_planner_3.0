from django.db import models
from django.conf import settings
from hardware.models import Facility, Connection, Hardware, Cabinet, Part
from defects.models import Defect


class ComparisonSet(models.Model):
    """Сохраненный набор выбранных элементов"""
    name = models.CharField(max_length=200, verbose_name='Название набора')
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='comparison_sets',
        verbose_name='Пользователь'
    )
    is_public = models.BooleanField(
        default=False,
        verbose_name='Общий доступ',
        help_text='Если включено, набор доступен всем пользователям'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата обновления')
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Набор для сравнения'
        verbose_name_plural = 'Наборы для сравнения'
    
    def __str__(self):
        return self.name
    
    def get_items_with_stats(self):
        """Получить элементы набора с их статистикой дефектов"""
        items_data = []
        for item in self.items.all():
            obj = item.get_item()
            if obj:
                # Считаем количество дефектов
                if item.item_type == 'facility':
                    defect_count = Defect.objects.filter(
                        part__cabinet__hardware__connection__facility=obj
                    ).count()
                elif item.item_type == 'connection':
                    defect_count = Defect.objects.filter(
                        part__cabinet__hardware__connection=obj
                    ).count()
                elif item.item_type == 'hardware':
                    defect_count = Defect.objects.filter(
                        part__cabinet__hardware=obj
                    ).count()
                elif item.item_type == 'cabinet':
                    defect_count = Defect.objects.filter(
                        part__cabinet=obj
                    ).count()
                elif item.item_type == 'part':
                    defect_count = Defect.objects.filter(
                        part=obj
                    ).count()
                else:
                    defect_count = 0
                
                items_data.append({
                    'type': item.item_type,
                    'type_display': item.get_item_type_display(),
                    'id': item.item_id,
                    'name': str(obj),
                    'defect_count': defect_count
                })
        return items_data
    
    def get_items_with_stats(self):
        """Получить элементы набора с их статистикой дефектов"""
        from analytics.helpers import get_defect_count, get_item_full_name
        
        items_data = []
        for item in self.items.all():
            obj = item.get_item()
            if obj:
                defect_count = get_defect_count(item.item_type, item.item_id)
                name = get_item_full_name(item.item_type, item.item_id)
                
                items_data.append({
                    'type': item.item_type,
                    'type_display': item.get_item_type_display(),
                    'id': item.item_id,
                    'name': name,
                    'defect_count': defect_count
                })
        
        items_data.sort(key=lambda x: x['defect_count'], reverse=True)
        return items_data


class ComparisonItem(models.Model):
    """Элемент сохраненного набора"""
    ITEM_TYPES = [
        ('facility', 'Объект'),
        ('connection', 'Присоединение'),
        ('hardware', 'Оборудование'),
        ('cabinet', 'Шкаф'),
        ('part', 'Деталь'),
    ]
    
    comparison_set = models.ForeignKey(
        ComparisonSet,
        on_delete=models.CASCADE,
        related_name='items',
        verbose_name='Набор'
    )
    item_type = models.CharField(max_length=20, choices=ITEM_TYPES, verbose_name='Тип')
    item_id = models.PositiveIntegerField(verbose_name='ID элемента')
    
    class Meta:
        unique_together = ['comparison_set', 'item_type', 'item_id']
    
    def get_item(self):
        """Получить объект элемента"""
        if self.item_type == 'facility':
            return Facility.objects.get(pk=self.item_id)
        elif self.item_type == 'connection':
            return Connection.objects.get(pk=self.item_id)
        elif self.item_type == 'hardware':
            return Hardware.objects.get(pk=self.item_id)
        elif self.item_type == 'cabinet':
            return Cabinet.objects.get(pk=self.item_id)
        elif self.item_type == 'part':
            return Part.objects.get(pk=self.item_id)
        return None
    
    def __str__(self):
        item = self.get_item()
        return f"{self.get_item_type_display()}: {item}"