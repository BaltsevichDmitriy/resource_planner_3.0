from django.urls import path
from analytics import views

app_name = 'analytics'

urlpatterns = [
    path('', views.AnalyticsTreeView.as_view(), name='analytics-tree'),
    path('analysis/', views.AnalyticsAnalysisView.as_view(), name='analysis'),
    path('analysis/<int:set_id>/', views.AnalyticsAnalysisView.as_view(), name='analysis'),
    path('selection/item-defects/', views.get_item_defects, name='item-defects'),
    path('item-defects-view/', views.item_defects_view, name='item-defects-view'),
    
    # URL для дерева
    path('facility/<int:pk>/ul/', views.FacilityUlView.as_view(), name='facility-ul'),
    path('facility/<int:pk>/li/', views.FacilityLiView.as_view(), name='facility-li'),
    path('connection/<int:pk>/ul/', views.ConnectionUlView.as_view(), name='connection-ul'),
    path('connection/<int:pk>/li/', views.ConnectionLiView.as_view(), name='connection-li'),
    path('hardware/<int:pk>/ul/', views.HardwareUlView.as_view(), name='hardware-ul'),
    path('hardware/<int:pk>/li/', views.HardwareLiView.as_view(), name='hardware-li'),
    path('cabinet/<int:pk>/ul/', views.CabinetUlView.as_view(), name='cabinet-ul'),
    path('cabinet/<int:pk>/li/', views.CabinetLiView.as_view(), name='cabinet-li'),
    path('part/<int:pk>/ul/', views.PartUlView.as_view(), name='part-ul'),
    path('part/<int:pk>/li/', views.PartLiView.as_view(), name='part-li'),
    
    # Эндпоинты для работы с выбранными элементами
    path('selection/add/', views.add_to_selection, name='add-to-selection'),
    path('selection/remove/', views.remove_from_selection, name='remove-from-selection'),
    path('selection/clear/', views.clear_selection, name='clear-selection'),
    path('selection/analyze/', views.analyze_selection, name='analyze-selection'),
    path('selection/item-name/', views.get_item_name, name='item-name'),
    
    # Эндпоинты для работы с наборами
    path('selection/save-form/', views.get_save_form_modal, name='save-form'),
    path('selection/save-set/', views.save_comparison_set, name='save-set'),
    path('selection/load-set/<int:pk>/', views.load_comparison_set, name='load-set'),
    path('selection/delete-set/<int:pk>/', views.delete_comparison_set, name='delete-set'),
    path('selection/sets-list/', views.comparison_sets_list, name='sets-list'),
]