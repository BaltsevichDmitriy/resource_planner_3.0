# Основные страницы аналитики
from django.shortcuts import get_object_or_404
from django.views.generic import TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin

from hardware.models import Facility
from analytics.models import ComparisonSet


class AnalyticsTreeView(LoginRequiredMixin, TemplateView):
    """Страница выбора элементов (конструктор аналитики)"""
    template_name = 'analytics/analytics_tree.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['object_list'] = Facility.objects.all()
        context['selected_items'] = self.request.session.get('selected_items', [])
        return context


class AnalyticsAnalysisView(LoginRequiredMixin, TemplateView):
    """Страница аналитики с графиками и фильтрами"""
    template_name = 'analytics/analytics_analysis.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        set_id = kwargs.get('set_id')
        comparison_set = get_object_or_404(ComparisonSet, pk=set_id, user=self.request.user)
        
        items_data = comparison_set.get_items_with_stats()
        
        context['comparison_set'] = comparison_set
        context['items'] = items_data
        context['total_items'] = len(items_data)
        context['total_defects'] = sum(item['defect_count'] for item in items_data)
        
        return context