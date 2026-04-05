from django.shortcuts import render, get_object_or_404
from django.views.generic import ListView, DetailView
from django.db.models import Q
from django.http import JsonResponse
from .models import Category, Article


class ArticleListView(ListView):
    """Список статей (главная страница документации)"""
    template_name = 'help/article_list.html'
    context_object_name = 'articles'
    
    def get_queryset(self):
        category_slug = self.kwargs.get('category_slug')
        if category_slug:
            self.category = get_object_or_404(Category, slug=category_slug)
            return Article.objects.filter(category=self.category, is_published=True, parent__isnull=True)
        return Article.objects.filter(is_published=True, parent__isnull=True)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Category.objects.all()
        context['current_category'] = getattr(self, 'category', None)
        return context


class ArticleDetailView(DetailView):
    """Детальная страница статьи"""
    template_name = 'help/article_detail.html'
    context_object_name = 'article'
    
    def get_object(self):
        category_slug = self.kwargs.get('category_slug')
        article_slug = self.kwargs.get('article_slug')
        return get_object_or_404(
            Article.objects.select_related('category'),
            category__slug=category_slug,
            slug=article_slug,
            is_published=True
        )
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Category.objects.all()
        return context


def search(request):
    """Поиск по статьям"""
    query = request.GET.get('q', '').strip()
    results = []
    
    if query:
        results = Article.objects.filter(
            Q(title__icontains=query) | Q(content__icontains=query),
            is_published=True
        ).select_related('category')[:50]
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        # AJAX запрос
        data = [{
            'title': r.title,
            'url': r.get_absolute_url(),
            'category': r.category.name,
            'excerpt': r.content[:150] + '...' if len(r.content) > 150 else r.content
        } for r in results]
        return JsonResponse({'results': data, 'query': query})
    
    # Обычный запрос
    return render(request, 'help/search_results.html', {
        'query': query,
        'results': results
    })