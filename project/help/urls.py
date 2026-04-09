from django.urls import path
from . import views

app_name = 'help'

urlpatterns = [
    path('', views.ArticleListView.as_view(), name='article_list'),
    path('search/', views.search, name='search'),
    
    path('todo/', views.TodoListView.as_view(), name='todo_list'),
    path('todo/create/', views.todo_create, name='todo_create'),
    path('todo/export/', views.export_todo_to_excel, name='todo_export'),
    path('todo/import/', views.import_todo_from_excel, name='todo_import'),
    path('todo/<int:pk>/update/', views.todo_update_field, name='todo_update'),
    path('todo/<int:pk>/edit/', views.todo_edit, name='todo_edit'),
    path('todo/<int:pk>/delete/', views.todo_delete, name='todo_delete'),

    
    path('<slug:category_slug>/', views.ArticleListView.as_view(), name='category_list'),
    path('<slug:category_slug>/<slug:article_slug>/', views.ArticleDetailView.as_view(), name='article_detail'),
]