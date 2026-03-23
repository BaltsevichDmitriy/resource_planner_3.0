from django.shortcuts import render, get_object_or_404
from django.views.generic import TemplateView, DetailView
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
import json

from hardware.models import Facility, Connection, Hardware, Cabinet, Part
from defects.models import Defect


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