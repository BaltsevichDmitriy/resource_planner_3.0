# Основные страницы аналитики
from django.shortcuts import get_object_or_404, redirect
from django.views.generic import TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q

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
    """Страница аналитики для сохраненного набора"""
    template_name = 'analytics/analytics_analysis.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        set_id = kwargs.get('set_id')
        
        try:
            comparison_set = ComparisonSet.objects.get(pk=set_id, user=self.request.user)
        except ComparisonSet.DoesNotExist:
            # Если набор не найден, перенаправляем на конструктор
            return redirect('analytics:analytics-tree')
        
        items_data = comparison_set.get_items_with_stats()
        
        # Получаем все наборы пользователя
        user_sets = ComparisonSet.objects.filter(user=self.request.user).order_by('-created_at')
        personal_sets = user_sets.filter(is_public=False)
        public_sets = user_sets.filter(is_public=True)
        
        context['comparison_set'] = comparison_set
        context['items'] = items_data
        context['total_items'] = len(items_data)
        context['total_defects'] = sum(item['defect_count'] for item in items_data)
        context['personal_sets'] = personal_sets
        context['public_sets'] = public_sets
        context['is_temp'] = False
        
        return context


class AnalyticsTempAnalysisView(LoginRequiredMixin, TemplateView):
    """Страница временной аналитики (без сохранения)"""
    template_name = 'analytics/analytics_analysis.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Получаем временные данные из сессии
        selected_items = self.request.session.get('temp_analysis_set', [])
        
        if not selected_items:
            return redirect('analytics:analytics-tree')
        
        items_data, total_defects = get_items_data_from_session(selected_items)
        
        # Создаем временный объект для отображения
        class TempSet:
            def __init__(self, name, user, items_count, created_at):
                self.name = name
                self.user = user
                self.is_public = False
                self.created_at = created_at
                self.pk = None
                self.items_count = items_count
        
        from django.utils import timezone
        temp_set = TempSet(
            name="Временный анализ",
            user=self.request.user,
            items_count=len(selected_items),
            created_at=timezone.now()
        )
        
        # Получаем все сохраненные наборы пользователя
        user_sets = ComparisonSet.objects.filter(user=self.request.user).order_by('-created_at')
        personal_sets = user_sets.filter(is_public=False)
        public_sets = user_sets.filter(is_public=True)
        
        context['comparison_set'] = temp_set
        context['items'] = items_data
        context['total_items'] = len(items_data)
        context['total_defects'] = total_defects
        context['personal_sets'] = personal_sets
        context['public_sets'] = public_sets
        context['is_temp'] = True
        
        return context