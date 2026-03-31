# Вьюхи для работы с сессией
import json
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.utils.timezone import localtime
from django.shortcuts import render, get_object_or_404
from django.urls import reverse
from django.utils import timezone
from datetime import datetime, timedelta

from hardware.models import Facility, Connection, Hardware, Cabinet, Part
from defects.models import Defect
from analytics.helpers import get_defect_count, get_item_full_name
from analytics.constants import TYPE_DISPLAY
from analytics.models import ComparisonSet, ComparisonItem
from analytics.helpers import format_datetime


@login_required
def add_to_selection(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        item_type = data.get('item_type')
        item_id = data.get('item_id')
        
        selected_items = request.session.get('selected_items', [])
        item_key = f"{item_type}_{item_id}"
        
        if item_key not in selected_items:
            selected_items.append(item_key)
        
        request.session['selected_items'] = selected_items
        
        return JsonResponse({
            'success': True,
            'selected_items': selected_items,
            'count': len(selected_items)
        })
    
    return JsonResponse({'success': False}, status=400)


@login_required
def remove_from_selection(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        item_type = data.get('item_type')
        item_id = data.get('item_id')
        
        selected_items = request.session.get('selected_items', [])
        item_key = f"{item_type}_{item_id}"
        
        if item_key in selected_items:
            selected_items.remove(item_key)
        
        request.session['selected_items'] = selected_items
        
        return JsonResponse({
            'success': True,
            'selected_items': selected_items,
            'count': len(selected_items)
        })
    
    return JsonResponse({'success': False}, status=400)


@login_required
def clear_selection(request):
    if request.method == 'POST':
        request.session['selected_items'] = []
        return JsonResponse({
            'success': True,
            'selected_items': [],
            'count': 0
        })
    
    return JsonResponse({'success': False}, status=400)


@login_required
def analyze_selection(request):
    """Анализ выбранных элементов - редирект на страницу аналитики"""
    if request.method == 'POST':
        data = json.loads(request.body)
        selected_items = data.get('items', [])
    else:
        selected_items = request.session.get('selected_items', [])
    
    if not selected_items:
        return JsonResponse({'error': 'Нет выбранных элементов'}, status=400)
    
    # Сохраняем в сессию
    request.session['selected_items'] = selected_items
    
    return JsonResponse({
        'success': True,
        'redirect_url': reverse('analytics:analysis')
    })


@login_required
def get_item_name(request):
    """Получение полного иерархического названия элемента"""
    item_type = request.GET.get('type')
    item_id = request.GET.get('id')
    
    if not item_type or not item_id:
        return JsonResponse({'error': 'Не указаны параметры'}, status=400)
    
    try:
        name = get_item_full_name(item_type, int(item_id))
        return JsonResponse({'name': name})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=404)
    

@login_required
def get_item_defects(request):
    """Получение списка дефектов для элемента"""
    item_type = request.GET.get('type')
    item_id = request.GET.get('id')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    
    if not item_type or not item_id:
        return JsonResponse({'error': 'Не указаны параметры'}, status=400)
    
    try:
        item_id = int(item_id)
        
        # Получаем queryset дефектов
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
            return JsonResponse({'error': 'Неизвестный тип'}, status=400)
        
        # Применяем фильтр по дате
        if date_from:
            defects = defects.filter(date__gte=date_from)
        if date_to:
            defects = defects.filter(date__lte=date_to)
        
        defects = defects.select_related(
            'part__cabinet__hardware__connection__facility',
            'employee'
        ).order_by('-date')
        
        defects_data = []
        for defect in defects:
            defects_data.append({
                'id': defect.id,
                'date': defect.date.strftime('%d.%m.%Y'),
                'description': defect.description[:100] + '...' if len(defect.description) > 100 else defect.description,
                'employee': str(defect.employee),
                'repair_date': defect.repair_date.strftime('%d.%m.%Y') if defect.repair_date else None,
                'element_name': str(defect.part.cabinet.hardware.connection.facility) if defect.part else 'Неизвестно'
            })
        
        return JsonResponse({
            'success': True,
            'defects': defects_data,
            'count': len(defects_data)
        })
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=404)
    

@login_required
def item_defects_view(request):
    """Отображение дефектов элемента в центральной области"""
    item_type = request.GET.get('type')
    item_id = request.GET.get('id')
    year = request.GET.get('year')
    
    if not item_type or not item_id:
        return render(request, 'analytics/includes/empty_content.html')
    
    try:
        item_id = int(item_id)
        
        # Получаем название элемента
        name = get_item_full_name(item_type, item_id)
        
        # Получаем дефекты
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
            return render(request, 'analytics/includes/empty_content.html')
        
        # Получаем доступные годы
        years = defects.dates('date', 'year').values_list('date__year', flat=True).distinct().order_by('-date__year')
        
        # Фильтр по году
        date_from = None
        date_to = None
        selected_year = None
        
        if year:
            try:
                selected_year = int(year)
                date_from = f"{selected_year}-01-01"
                date_to = f"{selected_year}-12-31"
                defects = defects.filter(date__year=selected_year)
            except ValueError:
                pass
        
        defects = defects.select_related(
            'part__cabinet__hardware__connection__facility',
            'employee'
        ).order_by('-date')
        
        context = {
            'item_name': name,
            'item_type': item_type,
            'item_id': item_id,
            'defects': defects,
            'defect_count': defects.count(),
            'years': years,
            'selected_year': selected_year,
        }
        
        return render(request, 'analytics/includes/item_defects_content.html', context)
        
    except Exception as e:
        return render(request, 'analytics/includes/empty_content.html', {'error': str(e)})