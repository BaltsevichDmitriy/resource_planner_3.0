# Основные страницы аналитики
from django.shortcuts import redirect
from django.views.generic import TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.utils import timezone

from hardware.models import Facility
from analytics.models import ComparisonSet
from analytics.helpers import get_items_data_from_session


class AnalyticsTreeView(LoginRequiredMixin, TemplateView):
    """Страница выбора элементов (конструктор аналитики)"""
    template_name = 'analytics/analytics_tree.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['object_list'] = Facility.objects.all()
        context['selected_items'] = self.request.session.get('selected_items', [])
        return context


class AnalyticsAnalysisView(LoginRequiredMixin, TemplateView):
    """Страница аналитики - может работать с ID набора или с сессией"""
    template_name = 'analytics/analytics_analysis.html'
    
    def dispatch(self, request, *args, **kwargs):
        set_id = kwargs.get('set_id')
        
        if set_id:
            # Если передан ID набора, проверяем его существование
            # Набор может быть либо личным пользователя, либо общим
            try:
                self.comparison_set = ComparisonSet.objects.get(
                    Q(pk=set_id) & (Q(user=request.user) | Q(is_public=True))
                )
                self.is_temp = False
            except ComparisonSet.DoesNotExist:
                return redirect('analytics:analytics-tree')
        else:
            # Если ID не передан, используем данные из сессии
            self.selected_items = request.session.get('selected_items', [])
            if not self.selected_items:
                return redirect('analytics:analytics-tree')
            self.comparison_set = None
            self.is_temp = True
        
        return super().dispatch(request, *args, **kwargs)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        if self.comparison_set:
            # Для сохраненного набора
            items_data = self.comparison_set.get_items_with_stats()
            context['comparison_set'] = self.comparison_set
            context['is_temp'] = False
        else:
            # Для временного анализа
            items_data, total_defects = get_items_data_from_session(self.selected_items)
            
            # Создаем временный объект
            class TempSet:
                def __init__(self, user):
                    self.name = "Текущий анализ"
                    self.user = user
                    self.is_public = False
                    self.created_at = timezone.now()
                    self.pk = None
            
            context['comparison_set'] = TempSet(self.request.user)
            context['is_temp'] = True
        
        # Личные наборы - только текущего пользователя
        personal_sets = ComparisonSet.objects.filter(
            user=self.request.user, 
            is_public=False
        ).order_by('-created_at')
        
        # Общие наборы - все, где is_public=True (включая наборы других пользователей)
        public_sets = ComparisonSet.objects.filter(
            is_public=True
        ).order_by('-created_at')
        
        context['personal_sets'] = personal_sets
        context['public_sets'] = public_sets
        context['items'] = items_data
        context['total_items'] = len(items_data)
        context['total_defects'] = sum(item['defect_count'] for item in items_data)
        
        return context