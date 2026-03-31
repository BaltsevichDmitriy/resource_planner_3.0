from analytics.views.analytics_views import AnalyticsTreeView, AnalyticsAnalysisView
from analytics.views.tree_views import (
    FacilityUlView, FacilityLiView,
    ConnectionUlView, ConnectionLiView,
    HardwareUlView, HardwareLiView,
    CabinetUlView, CabinetLiView,
    PartUlView, PartLiView,
)
from analytics.views.selection_views import (
    add_to_selection, remove_from_selection,
    clear_selection, analyze_selection, get_item_name, get_item_defects
)
from analytics.views.set_views import (
    get_save_form_modal, save_comparison_set,
    load_comparison_set, delete_comparison_set,
    comparison_sets_list
)

from analytics.views.selection_views import (
    add_to_selection, remove_from_selection,
    clear_selection, analyze_selection, get_item_name, get_item_defects, item_defects_view
)