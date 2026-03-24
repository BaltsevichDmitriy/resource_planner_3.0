# Вьюхи для дерева
from django.views.generic import DetailView
from hardware.models import Facility, Connection, Hardware, Cabinet, Part


class BaseTreeView(DetailView):
    """Базовый класс для вьюх дерева"""
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['selected_items'] = self.request.session.get('selected_items', [])
        return context


class FacilityUlView(BaseTreeView):
    model = Facility
    template_name = 'analytics/includes/menu_ul.html'


class FacilityLiView(BaseTreeView):
    model = Facility
    template_name = 'analytics/includes/menu_li.html'


class ConnectionUlView(BaseTreeView):
    model = Connection
    template_name = 'analytics/includes/menu_ul.html'


class ConnectionLiView(BaseTreeView):
    model = Connection
    template_name = 'analytics/includes/menu_li.html'


class HardwareUlView(BaseTreeView):
    model = Hardware
    template_name = 'analytics/includes/menu_ul.html'


class HardwareLiView(BaseTreeView):
    model = Hardware
    template_name = 'analytics/includes/menu_li.html'


class CabinetUlView(BaseTreeView):
    model = Cabinet
    template_name = 'analytics/includes/menu_ul.html'


class CabinetLiView(BaseTreeView):
    model = Cabinet
    template_name = 'analytics/includes/menu_li.html'


class PartUlView(BaseTreeView):
    model = Part
    template_name = 'analytics/includes/menu_ul.html'


class PartLiView(BaseTreeView):
    model = Part
    template_name = 'analytics/includes/menu_li.html'