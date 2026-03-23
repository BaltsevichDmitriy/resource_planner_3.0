from django.db import models
from django.conf import settings 
from hardware.models import Facility, Connection, Hardware, Cabinet, Part


class ComparisonSet(models.Model):
    """Модель для сохранения наборов сравниваемых элементов"""
    name = models.CharField(
        verbose_name='Название набора',
        max_length=200
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE,
        related_name='comparison_sets',
        verbose_name='Пользователь'
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата создания'
    )
    
    class Meta:
        verbose_name = 'Набор для сравнения'
        verbose_name_plural = 'Наборы для сравнения'
        ordering = ['-created_at']
    
    def __str__(self):
        return self.name


class ComparisonItem(models.Model):
    """Модель для хранения выбранных элементов"""
    ITEM_TYPES = [
        ('facility', 'Объект диспетчеризации'),
        ('connection', 'Присоединение'),
        ('hardware', 'Оборудование'),
        ('cabinet', 'Шкаф/панель'),
        ('part', 'Комплектующее/Деталь'),
    ]
    
    comparison_set = models.ForeignKey(
        ComparisonSet,
        on_delete=models.CASCADE,
        related_name='items',
        verbose_name='Набор для сравнения'
    )
    item_type = models.CharField(
        max_length=20,
        choices=ITEM_TYPES,
        verbose_name='Тип элемента'
    )
    item_id = models.PositiveIntegerField(
        verbose_name='ID элемента'
    )
    
    class Meta:
        verbose_name = 'Элемент для сравнения'
        verbose_name_plural = 'Элементы для сравнения'
        unique_together = ['comparison_set', 'item_type', 'item_id']
    
    def get_item(self):
        """Получить объект элемента по типу и ID"""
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