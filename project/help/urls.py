from django.urls import path
from . import views

app_name = 'help'

urlpatterns = [
    path('', views.ArticleListView.as_view(), name='article_list'),
    path('search/', views.search, name='search'),
    path('<slug:category_slug>/', views.ArticleListView.as_view(), name='category_list'),
    path('<slug:category_slug>/<slug:article_slug>/', views.ArticleDetailView.as_view(), name='article_detail'),
]