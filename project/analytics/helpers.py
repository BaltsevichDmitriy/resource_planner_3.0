# Вспомогательные функции
from defects.models import Defect
from hardware.models import Facility, Connection, Hardware, Cabinet, Part
from analytics.constants import TYPE_DISPLAY
from django.utils.timezone import localtime
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta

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


def get_defect_count_by_period(item_type, item_id, period_type=None, date_from=None, date_to=None):
    """Получить количество дефектов для элемента за период"""
    try:
        # Получаем queryset дефектов в зависимости от типа элемента
        if item_type == 'facility':
            defects = Defect.objects.filter(
                part__cabinet__hardware__connection__facility_id=item_id
            )
        elif item_type == 'connection':
            defects = Defect.objects.filter(
                part__cabinet__hardware__connection_id=item_id
            )
        elif item_type == 'hardware':
            defects = Defect.objects.filter(
                part__cabinet__hardware_id=item_id
            )
        elif item_type == 'cabinet':
            defects = Defect.objects.filter(
                part__cabinet_id=item_id
            )
        elif item_type == 'part':
            defects = Defect.objects.filter(
                part_id=item_id
            )
        else:
            return 0
        
        # Применяем фильтр по периоду
        today = datetime.now().date()
        
        if period_type == 'month':
            start_date = today - relativedelta(months=1)
            return defects.filter(date__gte=start_date).count()
        elif period_type == 'quarter':
            start_date = today - relativedelta(months=3)
            return defects.filter(date__gte=start_date).count()
        elif period_type == 'year':
            start_date = today - relativedelta(years=1)
            return defects.filter(date__gte=start_date).count()
        elif period_type == 'custom' and date_from and date_to:
            return defects.filter(date__gte=date_from, date__lte=date_to).count()
        else:
            return defects.count()
            
    except Exception:
        return 0


def get_items_data_with_periods(selected_items, date_from=None, date_to=None):
    """Получить данные по элементам с разбивкой по периодам"""
    items_data = []
    total_defects = 0
    total_month = 0
    total_quarter = 0
    total_year = 0
    total_custom = 0
    
    for item_key in selected_items:
        item_type, item_id = item_key.split('_')
        item_id = int(item_id)
        
        name = get_item_full_name(item_type, item_id)
        
        total_count = get_defect_count(item_type, item_id)
        month_count = get_defect_count_by_period(item_type, item_id, 'month')
        quarter_count = get_defect_count_by_period(item_type, item_id, 'quarter')
        year_count = get_defect_count_by_period(item_type, item_id, 'year')
        custom_count = get_defect_count_by_period(item_type, item_id, 'custom', date_from, date_to)
        
        total_defects += total_count
        total_month += month_count
        total_quarter += quarter_count
        total_year += year_count
        total_custom += custom_count
        
        items_data.append({
            'type': item_type,
            'type_display': TYPE_DISPLAY.get(item_type, item_type),
            'id': item_id,
            'name': name,
            'defect_count': total_count,
            'month_count': month_count,
            'quarter_count': quarter_count,
            'year_count': year_count,
            'custom_count': custom_count,
        })
    
    items_data.sort(key=lambda x: x['defect_count'], reverse=True)
    
    return items_data, {
        'total': total_defects,
        'month': total_month,
        'quarter': total_quarter,
        'year': total_year,
        'custom': total_custom,
    }


def get_items_data_with_custom_periods(selected_items, periods):
    """Получить данные по элементам с пользовательскими периодами - сохраняя порядок"""
    items_data = []
    totals = {key: 0 for key in periods.keys()}
    totals['all'] = 0
    
    # Сохраняем порядок - идем в том же порядке, что и selected_items
    for item_key in selected_items:
        item_type, item_id = item_key.split('_')
        item_id = int(item_id)
        
        name = get_item_full_name(item_type, item_id)
        all_count = get_defect_count(item_type, item_id)
        
        period_counts = {}
        for period_key, period_data in periods.items():
            date_from = datetime.strptime(period_data['date_from'], '%Y-%m-%d').date() if period_data['date_from'] else None
            date_to = datetime.strptime(period_data['date_to'], '%Y-%m-%d').date() if period_data['date_to'] else None
            count = get_defect_count_by_period(item_type, item_id, 'custom', date_from, date_to)
            period_counts[period_key] = count
            totals[period_key] += count
        
        totals['all'] += all_count
        
        items_data.append({
            'type': item_type,
            'id': item_id,
            'name': name,
            'all_count': all_count,
            'periods': period_counts,
        })
    
    return items_data, totals