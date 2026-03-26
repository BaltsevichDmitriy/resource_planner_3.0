# Вьюхи для работы с сохраненными наборами
import json
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.template.loader import render_to_string
from django.db.models import Q
from django.utils import timezone
from django.utils.timezone import localtime

from defects.models import Defect
from analytics.models import ComparisonSet, ComparisonItem
from analytics.forms import ComparisonSetSaveForm
from analytics.helpers import get_defect_count, get_items_data_from_session


@login_required
def get_save_form_modal(request):
    """Возвращает форму сохранения набора для модального окна"""
    # Получаем выбранные элементы из POST запроса (от JS)
    if request.method == 'POST':
        data = json.loads(request.body)
        selected_items = data.get('items', [])
    else:
        # Fallback на сессию (для обратной совместимости)
        selected_items = request.session.get('selected_items', [])
    
    if not selected_items:
        return JsonResponse({'error': 'Нет выбранных элементов'}, status=400)
    
    items_data, total_defects = get_items_data_from_session(selected_items)
    
    form = ComparisonSetSaveForm(user=request.user)
    
    html = render_to_string('analytics/includes/save_set_modal.html', {
        'form': form,
        'items': items_data,
        'total_defects': total_defects,
        'total_items': len(items_data),
        'user': request.user
    }, request=request)
    
    return JsonResponse({'success': True, 'html': html})


@login_required
def save_comparison_set(request):
    """Сохранение текущего набора выбранных элементов"""
    if request.method == 'POST':
        data = json.loads(request.body)
        set_name = data.get('name')
        is_public = data.get('is_public', False)
        selected_items = data.get('items', [])
        
        if not set_name:
            return JsonResponse({'error': 'Введите название набора'}, status=400)
        
        if not selected_items:
            return JsonResponse({'error': 'Нет выбранных элементов'}, status=400)
        
        form = ComparisonSetSaveForm({'name': set_name, 'is_public': is_public}, user=request.user)
        
        if form.is_valid():
            comparison_set = ComparisonSet.objects.create(
                name=form.cleaned_data['name'],
                user=request.user,
                is_public=form.cleaned_data['is_public']
            )
            
            total_defects = 0
            for index, item_key in enumerate(selected_items):
                item_type, item_id = item_key.split('_')
                item_id = int(item_id)
                
                defect_count = get_defect_count(item_type, item_id)
                total_defects += defect_count
                
                ComparisonItem.objects.create(
                    comparison_set=comparison_set,
                    item_type=item_type,
                    item_id=item_id,
                    order=index
                )
            
            return JsonResponse({
                'success': True,
                'redirect_url': reverse('analytics:analysis', kwargs={'set_id': comparison_set.pk}),
                'set_id': comparison_set.pk,
                'set_name': comparison_set.name,
                'items_count': len(selected_items),
                'total_defects': total_defects
            })
        else:
            errors = {}
            for field, error_list in form.errors.items():
                errors[field] = [str(e) for e in error_list]
            return JsonResponse({'error': errors}, status=400)
    
    return JsonResponse({'error': 'Метод не разрешен'}, status=405)


@login_required
def load_comparison_set(request, pk):
    """Загрузка сохраненного набора"""

    comparison_set = get_object_or_404(
        ComparisonSet.objects.filter(
            Q(pk=pk) & (Q(is_public=True) | Q(user=request.user))
        )
    )    
    selected_items = []
    items_data = []
    
    for item in comparison_set.items.all().order_by('order'):
        item_key = f"{item.item_type}_{item.item_id}"
        selected_items.append(item_key)
        
        obj = item.get_item()
        if obj:
            items_data.append({
                'key': item_key,
                'type': item.item_type,
                'id': item.item_id,
                'name': str(obj),
                'order': item.order
            })
    
    request.session['selected_items'] = selected_items
    
    return JsonResponse({
        'success': True,
        'selected_items': selected_items,
        'items': items_data,
        'count': len(selected_items)
    })


@login_required
def delete_comparison_set(request, pk):
    """Удаление сохраненного набора"""
    if request.method == 'POST':
        # Любой авторизованный пользователь может удалить общий набор
        # Личные наборы - только владелец
        comparison_set = get_object_or_404(
            ComparisonSet.objects.filter(
                Q(pk=pk) & (Q(is_public=True) | Q(user=request.user))
            )
        )        
        comparison_set.delete()
        return JsonResponse({'success': True})    
    return JsonResponse({'error': 'Метод не разрешен'}, status=405)


@login_required
def comparison_sets_list(request):
    """Список сохраненных наборов пользователя"""
    sets = ComparisonSet.objects.filter(user=request.user)
    data = [
        {
            'id': s.id,
            'name': s.name,
            'created_at': s.created_at.strftime('%d.%m.%Y %H:%M'),
            'items_count': s.items.count()
        }
        for s in sets
    ]
    return JsonResponse({'sets': data})