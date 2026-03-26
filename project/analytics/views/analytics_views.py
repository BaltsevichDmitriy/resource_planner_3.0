# Основные страницы аналитики
from django.shortcuts import redirect
from django.views.generic import TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.utils import timezone
from datetime import datetime, timedelta

from hardware.models import Facility
from analytics.models import ComparisonSet
from analytics.helpers import get_items_data_with_custom_periods
from analytics.helpers import get_defect_count_by_period, get_item_full_name, get_defect_count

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
        
        # Определяем today ПЕРВЫМ делом
        today = datetime.now().date()
        
        # Получаем параметры периодов из GET
        self.periods = {
            'period1': {
                'name': request.GET.get('period1_name', 'Неделя'),
                'date_from': request.GET.get('period1_from', (today - timedelta(days=7)).strftime('%Y-%m-%d')),
                'date_to': request.GET.get('period1_to', today.strftime('%Y-%m-%d'))
            },
            'period2': {
                'name': request.GET.get('period2_name', 'Месяц'),
                'date_from': request.GET.get('period2_from', (today - timedelta(days=30)).strftime('%Y-%m-%d')),
                'date_to': request.GET.get('period2_to', today.strftime('%Y-%m-%d'))
            },
            'period3': {
                'name': request.GET.get('period3_name', 'Квартал'),
                'date_from': request.GET.get('period3_from', (today - timedelta(days=90)).strftime('%Y-%m-%d')),
                'date_to': request.GET.get('period3_to', today.strftime('%Y-%m-%d'))
            },
            'period4': {
                'name': request.GET.get('period4_name', 'Год'),
                'date_from': request.GET.get('period4_from', (today - timedelta(days=365)).strftime('%Y-%m-%d')),
                'date_to': request.GET.get('period4_to', today.strftime('%Y-%m-%d'))
            }
        }
        
        if set_id:
            try:
                self.comparison_set = ComparisonSet.objects.get(
                    Q(pk=set_id) & (Q(user=request.user) | Q(is_public=True))
                )
                self.is_temp = False
                self.selected_items = None
            except ComparisonSet.DoesNotExist:
                return redirect('analytics:analytics-tree')
        else:
            self.selected_items = request.session.get('selected_items', [])
            if not self.selected_items:
                return redirect('analytics:analytics-tree')
            self.comparison_set = None
            self.is_temp = True
        
        return super().dispatch(request, *args, **kwargs)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
    
        if self.comparison_set:
            items_data = []
            totals = {key: 0 for key in self.periods.keys()}
            totals['all'] = 0
            
            for item in self.comparison_set.items.all().order_by('order'):
                name = get_item_full_name(item.item_type, item.item_id)
                all_count = get_defect_count(item.item_type, item.item_id)
                
                period_counts = {}
                for period_key, period_data in self.periods.items():
                    if period_data.get('date_from') and period_data.get('date_to'):
                        date_from = datetime.strptime(period_data['date_from'], '%Y-%m-%d').date()
                        date_to = datetime.strptime(period_data['date_to'], '%Y-%m-%d').date()
                        count = get_defect_count_by_period(item.item_type, item.item_id, 'custom', date_from, date_to)
                    else:
                        count = 0
                    period_counts[period_key] = count
                    totals[period_key] += count
                
                totals['all'] += all_count
                
                items_data.append({
                    'type': item.item_type,
                    'id': item.item_id,
                    'name': name,
                    'all_count': all_count,
                    'periods': period_counts,
                })
            
            context['comparison_set'] = self.comparison_set
            context['is_temp'] = False
            
        else:
            # Для временного анализа - используем helpers
            from analytics.helpers import get_items_data_with_custom_periods
            items_data, totals = get_items_data_with_custom_periods(self.selected_items, self.periods)
            
            class TempSet:
                def __init__(self, user):
                    self.name = "Текущий анализ"
                    self.user = user
                    self.is_public = False
                    self.created_at = timezone.now()
                    self.pk = None
            
            context['comparison_set'] = TempSet(self.request.user)
            context['is_temp'] = True
        
        # Получаем все наборы пользователя
        personal_sets = ComparisonSet.objects.filter(
            user=self.request.user, 
            is_public=False
        ).order_by('-created_at')
        public_sets = ComparisonSet.objects.filter(
            is_public=True
        ).order_by('-created_at')
        
        context['personal_sets'] = personal_sets
        context['public_sets'] = public_sets
        context['items'] = items_data
        context['totals'] = totals
        context['periods'] = self.periods
        
        return context