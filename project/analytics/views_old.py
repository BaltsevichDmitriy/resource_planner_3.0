from django.shortcuts import render, get_object_or_404
from django.urls import reverse
from django.views.generic import TemplateView, DetailView
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.template.loader import render_to_string
import json

from hardware.models import Facility, Connection, Hardware, Cabinet, Part
from defects.models import Defect
from analytics.models import ComparisonSet, ComparisonItem
from analytics.forms import ComparisonSetSaveForm


class AnalyticsTreeView(LoginRequiredMixin, TemplateView):
    template_name = 'analytics/analytics_tree.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['object_list'] = Facility.objects.all()
        context['selected_items'] = self.request.session.get('selected_items', [])
        return context


# Вьюхи для дерева
class FacilityUlView(DetailView):
    model = Facility
    template_name = 'analytics/includes/menu_ul.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['selected_items'] = self.request.session.get('selected_items', [])
        return context


class FacilityLiView(DetailView):
    model = Facility
    template_name = 'analytics/includes/menu_li.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['selected_items'] = self.request.session.get('selected_items', [])
        return context


class ConnectionUlView(DetailView):
    model = Connection
    template_name = 'analytics/includes/menu_ul.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['selected_items'] = self.request.session.get('selected_items', [])
        return context


class ConnectionLiView(DetailView):
    model = Connection
    template_name = 'analytics/includes/menu_li.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['selected_items'] = self.request.session.get('selected_items', [])
        return context


class HardwareUlView(DetailView):
    model = Hardware
    template_name = 'analytics/includes/menu_ul.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['selected_items'] = self.request.session.get('selected_items', [])
        return context


class HardwareLiView(DetailView):
    model = Hardware
    template_name = 'analytics/includes/menu_li.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['selected_items'] = self.request.session.get('selected_items', [])
        return context


class CabinetUlView(DetailView):
    model = Cabinet
    template_name = 'analytics/includes/menu_ul.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['selected_items'] = self.request.session.get('selected_items', [])
        return context


class CabinetLiView(DetailView):
    model = Cabinet
    template_name = 'analytics/includes/menu_li.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['selected_items'] = self.request.session.get('selected_items', [])
        return context


class PartUlView(DetailView):
    model = Part
    template_name = 'analytics/includes/menu_ul.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['selected_items'] = self.request.session.get('selected_items', [])
        return context


class PartLiView(DetailView):
    model = Part
    template_name = 'analytics/includes/menu_li.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['selected_items'] = self.request.session.get('selected_items', [])
        return context
    
class AnalyticsAnalysisView(LoginRequiredMixin, TemplateView):
    """Страница аналитики с графиками и фильтрами"""
    template_name = 'analytics/analytics_analysis.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        set_id = kwargs.get('set_id')
        comparison_set = get_object_or_404(ComparisonSet, pk=set_id, user=self.request.user)
        
        # Получаем элементы набора с их статистикой
        items_data = comparison_set.get_items_with_stats()
        
        context['comparison_set'] = comparison_set
        context['items'] = items_data
        context['total_items'] = len(items_data)
        context['total_defects'] = sum(item['defect_count'] for item in items_data)
        
        return context
    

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
    selected_items = request.session.get('selected_items', [])
    
    if not selected_items:
        return JsonResponse({'error': 'Нет выбранных элементов'}, status=400)
    
    items_data = []
    total_defects = 0
    
    for item_key in selected_items:
        item_type, item_id = item_key.split('_')
        item_id = int(item_id)
        
        try:
            if item_type == 'facility':
                obj = Facility.objects.get(pk=item_id)
                defect_count = Defect.objects.filter(
                    part__cabinet__hardware__connection__facility=obj
                ).count()
                name = obj.abbreviation
            elif item_type == 'connection':
                obj = Connection.objects.get(pk=item_id)
                defect_count = Defect.objects.filter(
                    part__cabinet__hardware__connection=obj
                ).count()
                name = f"{obj.facility.abbreviation} {obj.abbreviation}"
            elif item_type == 'hardware':
                obj = Hardware.objects.get(pk=item_id)
                defect_count = Defect.objects.filter(
                    part__cabinet__hardware=obj
                ).count()
                name = obj.name
            elif item_type == 'cabinet':
                obj = Cabinet.objects.get(pk=item_id)
                defect_count = Defect.objects.filter(
                    part__cabinet=obj
                ).count()
                name = obj.abbreviation
            elif item_type == 'part':
                obj = Part.objects.get(pk=item_id)
                defect_count = Defect.objects.filter(
                    part=obj
                ).count()
                name = f"{obj.name}"
            else:
                continue
                
            total_defects += defect_count
            
            items_data.append({
                'type': item_type,
                'type_display': dict([
                    ('facility', 'Объект'),
                    ('connection', 'Присоединение'),
                    ('hardware', 'Оборудование'),
                    ('cabinet', 'Шкаф'),
                    ('part', 'Комплектующее')
                ]).get(item_type, item_type),
                'id': item_id,
                'name': name,
                'defect_count': defect_count
            })
        except Exception as e:
            continue
    
    items_data.sort(key=lambda x: x['defect_count'], reverse=True)
    
    return JsonResponse({
        'success': True,
        'items': items_data,
        'total_items': len(items_data),
        'total_defects': total_defects
    })


#///////////////////////////////////////////////

@login_required
def get_item_name(request):
    """Получение полного иерархического названия элемента"""
    item_type = request.GET.get('type')
    item_id = request.GET.get('id')
    
    if not item_type or not item_id:
        return JsonResponse({'error': 'Не указаны параметры'}, status=400)
    
    try:
        item_id = int(item_id)
        
        if item_type == 'facility':
            obj = Facility.objects.get(pk=item_id)
            name = obj.abbreviation  # "СШГЭС"
            
        elif item_type == 'connection':
            obj = Connection.objects.select_related('facility').get(pk=item_id)
            name = f"{obj.facility.abbreviation}.{obj.abbreviation}"  # "СШГЭС.Г9"
            
        elif item_type == 'hardware':
            obj = Hardware.objects.select_related('connection__facility').get(pk=item_id)
            parts = []
            if obj.connection:
                if obj.connection.facility:
                    parts.append(obj.connection.facility.abbreviation)
                parts.append(obj.connection.abbreviation)
            parts.append(obj.abbreviation or obj.name)
            name = ".".join(parts)  # "СШГЭС.Г9.МНУ ГА"
            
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
            name = ".".join(parts)  # "СШГЭС.Г9.МНУ ГА.Г9.МА6"
            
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
            name = ".".join(parts)  # "СШГЭС.Г9.МНУ ГА.Г9.МА6.RTD47"
            
        else:
            return JsonResponse({'error': 'Неизвестный тип'}, status=400)
        
        return JsonResponse({'name': name})
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=404)


@login_required
def get_save_form_modal(request):
    """Возвращает форму сохранения набора для модального окна"""
    selected_items = request.session.get('selected_items', [])
    
    if not selected_items:
        return JsonResponse({'error': 'Нет выбранных элементов'}, status=400)
    
    # Получаем данные по выбранным элементам с количеством дефектов
    items_data = []
    total_defects = 0
    
    for item_key in selected_items:
        item_type, item_id = item_key.split('_')
        item_id = int(item_id)
        
        try:
            if item_type == 'facility':
                obj = Facility.objects.get(pk=item_id)
                name = obj.abbreviation
                defect_count = Defect.objects.filter(
                    part__cabinet__hardware__connection__facility=obj
                ).count()
            elif item_type == 'connection':
                obj = Connection.objects.select_related('facility').get(pk=item_id)
                name = f"{obj.facility.abbreviation}.{obj.abbreviation}"
                defect_count = Defect.objects.filter(
                    part__cabinet__hardware__connection=obj
                ).count()
            elif item_type == 'hardware':
                obj = Hardware.objects.select_related('connection__facility').get(pk=item_id)
                parts = []
                if obj.connection:
                    if obj.connection.facility:
                        parts.append(obj.connection.facility.abbreviation)
                    parts.append(obj.connection.abbreviation)
                parts.append(obj.abbreviation or obj.name)
                name = ".".join(parts)
                defect_count = Defect.objects.filter(
                    part__cabinet__hardware=obj
                ).count()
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
                name = ".".join(parts)
                defect_count = Defect.objects.filter(
                    part__cabinet=obj
                ).count()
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
                name = ".".join(parts)
                defect_count = Defect.objects.filter(
                    part=obj
                ).count()
            else:
                continue
            
            total_defects += defect_count
            
            items_data.append({
                'type': item_type,
                'type_display': {
                    'facility': 'Объект',
                    'connection': 'Присоединение',
                    'hardware': 'Оборудование',
                    'cabinet': 'Шкаф',
                    'part': 'Деталь'
                }.get(item_type, item_type),
                'id': item_id,
                'name': name,
                'defect_count': defect_count
            })
        except Exception as e:
            continue
    
    items_data.sort(key=lambda x: x['defect_count'], reverse=True)
    
    # Создаем форму
    form = ComparisonSetSaveForm(user=request.user)
    
    # Рендерим HTML
    html = render_to_string('analytics/includes/save_set_modal.html', {
        'form': form,
        'items': items_data,
        'total_defects': total_defects,
        'total_items': len(items_data),
        'user': request.user
    }, request=request)
    
    return JsonResponse({
        'success': True,
        'html': html
    })


@login_required
def save_comparison_set(request):
    """Сохранение текущего набора выбранных элементов и редирект на страницу аналитики"""
    if request.method == 'POST':
        form = ComparisonSetSaveForm(request.POST, user=request.user)
        selected_items = request.session.get('selected_items', [])
        
        if not selected_items:
            return JsonResponse({'error': 'Нет выбранных элементов'}, status=400)
        
        if form.is_valid():
            comparison_set = ComparisonSet.objects.create(
                name=form.cleaned_data['name'],
                user=request.user,
                is_public=form.cleaned_data['is_public']
            )
            
            total_defects = 0
            for item_key in selected_items:
                item_type, item_id = item_key.split('_')
                item_id = int(item_id)
                
                # Считаем дефекты для статистики
                if item_type == 'facility':
                    defect_count = Defect.objects.filter(
                        part__cabinet__hardware__connection__facility_id=item_id
                    ).count()
                elif item_type == 'connection':
                    defect_count = Defect.objects.filter(
                        part__cabinet__hardware__connection_id=item_id
                    ).count()
                elif item_type == 'hardware':
                    defect_count = Defect.objects.filter(
                        part__cabinet__hardware_id=item_id
                    ).count()
                elif item_type == 'cabinet':
                    defect_count = Defect.objects.filter(
                        part__cabinet_id=item_id
                    ).count()
                elif item_type == 'part':
                    defect_count = Defect.objects.filter(
                        part_id=item_id
                    ).count()
                else:
                    defect_count = 0
                
                total_defects += defect_count
                
                ComparisonItem.objects.create(
                    comparison_set=comparison_set,
                    item_type=item_type,
                    item_id=item_id
                )
            
            # Возвращаем URL для редиректа
            return JsonResponse({
                'success': True,
                'redirect_url': reverse('analytics:analysis', kwargs={'set_id': comparison_set.pk}),
                'set_id': comparison_set.pk,
                'set_name': comparison_set.name,
                'is_public': comparison_set.is_public,
                'created_at': comparison_set.created_at.strftime('%d.%m.%Y %H:%M'),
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
    comparison_set = get_object_or_404(ComparisonSet, pk=pk, user=request.user)
    
    # Восстанавливаем выбранные элементы в сессию
    selected_items = []
    for item in comparison_set.items.all():
        selected_items.append(f"{item.item_type}_{item.item_id}")
    
    request.session['selected_items'] = selected_items
    
    # Возвращаем список элементов с названиями
    items_data = []
    for item in comparison_set.items.all():
        obj = item.get_item()
        if obj:
            items_data.append({
                'key': f"{item.item_type}_{item.item_id}",
                'type': item.item_type,
                'id': item.item_id,
                'name': str(obj)
            })
    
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
        comparison_set = get_object_or_404(ComparisonSet, pk=pk, user=request.user)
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


#//////////////////////////////////
