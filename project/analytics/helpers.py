# Вспомогательные функции
from defects.models import Defect
from hardware.models import Facility, Connection, Hardware, Cabinet, Part
from analytics.constants import TYPE_DISPLAY
from django.utils.timezone import localtime

def format_datetime(dt):
    """Форматирует datetime в локальное время"""
    if not dt:
        return ''
    return localtime(dt).strftime('%d.%m.%Y %H:%M')


def get_defect_count(item_type, item_id):
    """Получить количество дефектов для элемента"""
    try:
        if item_type == 'facility':
            return Defect.objects.filter(
                part__cabinet__hardware__connection__facility_id=item_id
            ).count()
        elif item_type == 'connection':
            return Defect.objects.filter(
                part__cabinet__hardware__connection_id=item_id
            ).count()
        elif item_type == 'hardware':
            return Defect.objects.filter(
                part__cabinet__hardware_id=item_id
            ).count()
        elif item_type == 'cabinet':
            return Defect.objects.filter(
                part__cabinet_id=item_id
            ).count()
        elif item_type == 'part':
            return Defect.objects.filter(
                part_id=item_id
            ).count()
        return 0
    except Exception:
        return 0


def get_item_full_name(item_type, item_id):
    """Получить полное иерархическое название элемента"""
    try:
        if item_type == 'facility':
            obj = Facility.objects.get(pk=item_id)
            return obj.abbreviation
        
        elif item_type == 'connection':
            obj = Connection.objects.select_related('facility').get(pk=item_id)
            return f"{obj.facility.abbreviation}.{obj.abbreviation}"
        
        elif item_type == 'hardware':
            obj = Hardware.objects.select_related('connection__facility').get(pk=item_id)
            parts = []
            if obj.connection:
                if obj.connection.facility:
                    parts.append(obj.connection.facility.abbreviation)
                parts.append(obj.connection.abbreviation)
            parts.append(obj.abbreviation or obj.name)
            return ".".join(parts)
        
        elif item_type == 'cabinet':
            obj = Cabinet.objects.select_related(
                'hardware__connection__facility'
            ).get(pk=item_id)
            parts = []
            if obj.hardware:
                if obj.hardware.connection:
                    if obj.hardware.connection.facility:
                        parts.append(obj.hardware.connection.facility.abbreviation)
                    parts.append(obj.hardware.connection.abbreviation)
                parts.append(obj.hardware.abbreviation or obj.hardware.name)
            parts.append(obj.abbreviation)
            return ".".join(parts)
        
        elif item_type == 'part':
            obj = Part.objects.select_related(
                'cabinet__hardware__connection__facility',
                'component'
            ).get(pk=item_id)
            parts = []
            if obj.cabinet:
                if obj.cabinet.hardware:
                    if obj.cabinet.hardware.connection:
                        if obj.cabinet.hardware.connection.facility:
                            parts.append(obj.cabinet.hardware.connection.facility.abbreviation)
                        parts.append(obj.cabinet.hardware.connection.abbreviation)
                    parts.append(obj.cabinet.hardware.abbreviation or obj.cabinet.hardware.name)
                parts.append(obj.cabinet.abbreviation)
            parts.append(obj.name)
            return ".".join(parts)
        
        return f"{item_type} {item_id}"
        
    except Exception:
        return f"{item_type} {item_id}"


def get_items_data_from_session(selected_items):
    """Получить данные по элементам из сессии"""
    items_data = []
    total_defects = 0
    
    for item_key in selected_items:
        item_type, item_id = item_key.split('_')
        item_id = int(item_id)
        
        name = get_item_full_name(item_type, item_id)
        defect_count = get_defect_count(item_type, item_id)
        
        total_defects += defect_count
        
        items_data.append({
            'type': item_type,
            'type_display': TYPE_DISPLAY.get(item_type, item_type),
            'id': item_id,
            'name': name,
            'defect_count': defect_count
        })
    
    items_data.sort(key=lambda x: x['defect_count'], reverse=True)
    
    return items_data, total_defects