# Вьюхи для работы с сессией
import json
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.utils.timezone import localtime

from hardware.models import Facility, Connection, Hardware, Cabinet, Part
from defects.models import Defect
from analytics.helpers import get_defect_count, get_item_full_name
from analytics.constants import TYPE_DISPLAY

from analytics.models import ComparisonSet, ComparisonItem
from django.urls import reverse
from django.utils import timezone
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
    
    comparison_set = ComparisonSet.objects.create(
        name=f"Анализ {format_datetime(timezone.now())}",
        user=request.user,
        is_public=False
    )
    
    for item_key in selected_items:
        item_type, item_id = item_key.split('_')
        ComparisonItem.objects.create(
            comparison_set=comparison_set,
            item_type=item_type,
            item_id=int(item_id)
        )
    
    request.session['selected_items'] = selected_items
    
    return JsonResponse({
        'success': True,
        'redirect_url': reverse('analytics:analysis', kwargs={'set_id': comparison_set.pk})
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