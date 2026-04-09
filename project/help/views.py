from django.utils import timezone
from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, DetailView, UpdateView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Q
from django.http import JsonResponse, HttpResponse
from django.urls import reverse
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
import io
from datetime import datetime

from .models import Category, Article, TodoItem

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

class TodoListView(LoginRequiredMixin, ListView):
    """Список задач TODO"""
    model = TodoItem
    template_name = 'help/todo_list.html'
    context_object_name = 'todos'
    paginate_by = 100
    
    def get_queryset(self):
        queryset = TodoItem.objects.all().order_by('id')
        status = self.request.GET.get('status')
        page = self.request.GET.get('page')
        category = self.request.GET.get('category')
        
        if status:
            queryset = queryset.filter(status=status)
        if page:
            queryset = queryset.filter(page__icontains=page)
        if category:
            queryset = queryset.filter(category=category)
            
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['pages'] = TodoItem.objects.values_list('page', flat=True).distinct()
        context['current_status'] = self.request.GET.get('status', '')
        context['current_page'] = self.request.GET.get('page', '')
        context['current_category'] = self.request.GET.get('category', '')
        return context


class TodoUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """Редактирование задачи"""
    model = TodoItem
    template_name = 'help/todo_form.html'
    fields = ['executor']
    
    def test_func(self):
        obj = self.get_object()
        return self.request.user.is_superuser or obj.author == self.request.user
    
    def get_success_url(self):
        return reverse('help:todo_list')
    
    def form_valid(self, form):
        return super().form_valid(form)


@login_required
def todo_create(request):
    """Создание новой задачи"""
    if request.method == 'POST':
        todo = TodoItem(
            page=request.POST.get('page'),
            essence=request.POST.get('essence'),
            reason=request.POST.get('reason', ''),
            comments=request.POST.get('comments', ''),
            executor=request.POST.get('executor', ''),
            author=request.user
        )
        todo.save()
        return redirect('help:todo_list')
    
    return render(request, 'help/todo_form.html', {'is_create': True})


@login_required
def todo_update_field(request, pk):
    """AJAX обновление поля"""
    todo = get_object_or_404(TodoItem, pk=pk)
    
    # Проверка прав: только создатель или админ
    if not (request.user.is_superuser or todo.author == request.user):
        return JsonResponse({'error': 'Нет прав'}, status=403)
    
    if request.method == 'POST':
        field = request.POST.get('field')
        value = request.POST.get('value')
        
        if field == 'status':
            todo.status = value
            if value == 'DONE' and not todo.done_date:
                todo.done_date = timezone.now().date()
            elif value != 'DONE':
                todo.done_date = None
        elif field == 'executor':
            todo.executor = value
        elif field == 'done_date':
            todo.done_date = value if value else None
        elif field == 'page':
            todo.page = value
        elif field == 'essence':
            if todo.created_date == timezone.now().date() and todo.essence != value:
                todo.essence_edited_at = timezone.now()
                todo.essence_edited_by = request.user.get_full_name() or request.user.username
            todo.essence = value
        elif field == 'reason':
            if todo.created_date == timezone.now().date() and todo.reason != value:
                todo.reason_edited_at = timezone.now()
                todo.reason_edited_by = request.user.get_full_name() or request.user.username
            todo.reason = value
        elif field == 'comments':
            todo.comments = value
        
        todo.save()
        
        if field == 'essence':
            return JsonResponse({'value': todo.get_essence_display()})
        elif field == 'reason':
            return JsonResponse({'value': todo.get_reason_display()})
        elif field == 'status':
            return JsonResponse({'value': todo.status, 'done_date': todo.done_date.strftime('%d.%m.%Y') if todo.done_date else ''})
        
        return JsonResponse({'value': value})
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)

@login_required
def todo_edit(request, pk):
    """Полное редактирование задачи через форму"""
    todo = get_object_or_404(TodoItem, pk=pk)
    
    # Проверка прав
    if not (request.user.is_superuser or todo.author == request.user):
        return redirect('help:todo_list')
    
    if request.method == 'POST':
        # Обновляем обычные поля (кроме author и created_date)
        todo.page = request.POST.get('page')
        todo.essence = request.POST.get('essence')
        todo.reason = request.POST.get('reason', '')
        todo.comments = request.POST.get('comments', '')
        todo.executor = request.POST.get('executor', '')
        todo.category = request.POST.get('category')
        todo.status = request.POST.get('status')
        
        # Обработка даты "Сделано"
        done_date = request.POST.get('done_date')
        if done_date:
            todo.done_date = done_date
        elif todo.status != 'DONE':
            todo.done_date = None
        
        # Сохраняем обычные поля
        todo.save()
        
        # Админ может редактировать автора и дату создания (обход auto_now_add)
        if request.user.is_superuser:
            update_data = {}
            
            author_id = request.POST.get('author')
            if author_id:
                update_data['author_id'] = author_id
            
            created_date = request.POST.get('created_date')
            if created_date:
                update_data['created_date'] = created_date
            
            # Используем update() чтобы обойти auto_now_add и сигналы
            if update_data:
                TodoItem.objects.filter(pk=todo.pk).update(**update_data)
                todo.refresh_from_db()
        
        # Отметка о редактировании
        if todo.created_date == timezone.now().date():
            editor_name = request.user.get_full_name() or request.user.username
            todo.essence_edited_by = editor_name
            todo.reason_edited_by = editor_name
            todo.save(update_fields=['essence_edited_by', 'reason_edited_by'])
        
        return redirect('help:todo_list')
    
    # Получаем список пользователей для админа
    User = get_user_model()
    users = User.objects.all() if request.user.is_superuser else []
    
    return render(request, 'help/todo_edit.html', {
        'todo': todo,
        'category_choices': TodoItem.CATEGORY_CHOICES,
        'status_choices': TodoItem.STATUS_CHOICES,
        'users': users,
        'is_admin': request.user.is_superuser,
    })


@login_required
def export_todo_to_excel(request):
    """Экспорт TODO-листа в Excel"""
    queryset = TodoItem.objects.all()
    status = request.GET.get('status')
    page = request.GET.get('page')
    category = request.GET.get('category')
    
    if status:
        queryset = queryset.filter(status=status)
    if page:
        queryset = queryset.filter(page__icontains=page)
    if category:
        queryset = queryset.filter(category=category)
    
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "TODO-лист"
    
    # Стили
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="0d6efd", end_color="0d6efd", fill_type="solid")
    header_alignment = Alignment(horizontal="center", vertical="center")
    cell_alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    # Заголовки
    headers = ['№', 'Страница', 'Суть', 'Категория', 'Статус', 'Придумано', 'Сделано', 'Автор идеи', 'Исполнитель', 'ЗАЧЕМ', 'Примечания']
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment
        cell.border = thin_border
    
    # Данные
    category_map = {'function': 'Функционал', 'design': 'Эстетика', 'content': 'Наполнение'}
    status_map = {'TODO': 'TODO', 'DONE': 'DONE', '': '---'}
    
    for row_num, todo in enumerate(queryset, 2):
        ws.cell(row=row_num, column=1, value=row_num-1).border = thin_border
        ws.cell(row=row_num, column=2, value=todo.page).border = thin_border
        ws.cell(row=row_num, column=3, value=todo.essence).border = thin_border
        ws.cell(row=row_num, column=4, value=category_map.get(todo.category, '')).border = thin_border
        ws.cell(row=row_num, column=5, value=status_map.get(todo.status, '')).border = thin_border
        ws.cell(row=row_num, column=6, value=todo.created_date.strftime('%d.%m.%Y') if todo.created_date else '').border = thin_border
        ws.cell(row=row_num, column=7, value=todo.done_date.strftime('%d.%m.%Y') if todo.done_date else '').border = thin_border
        ws.cell(row=row_num, column=8, value=todo.author.get_full_name() or todo.author.username).border = thin_border
        ws.cell(row=row_num, column=9, value=todo.executor).border = thin_border
        ws.cell(row=row_num, column=10, value=todo.reason).border = thin_border
        ws.cell(row=row_num, column=11, value=todo.comments).border = thin_border
        
        for col in range(1, 12):
            ws.cell(row=row_num, column=col).alignment = cell_alignment
    
    # Ширина колонок
    column_widths = [5, 20, 50, 15, 10, 12, 12, 18, 18, 50, 40]
    for i, width in enumerate(column_widths, 1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = width
    
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename="todo_list.xlsx"'
    wb.save(response)
    return response


#@staff_member_required
def import_todo_from_excel(request):
    """Импорт TODO-листа из Excel (только для персонала)"""
    if request.method == 'POST' and request.FILES.get('excel_file'):
        excel_file = request.FILES['excel_file']
        
        try:
            wb = openpyxl.load_workbook(io.BytesIO(excel_file.read()))
            ws = wb.active
            
            created_count = 0
            errors = []
            
            for row_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
                if not row[1] and not row[2]:
                    continue
                
                category_map_reverse = {'Функционал': 'function', 'Эстетика': 'design', 'Наполнение': 'content'}
                status_map_reverse = {'TODO': 'TODO', 'DONE': 'DONE', '---': ''}
                
                try:
                    todo = TodoItem(
                        page=str(row[1]) if row[1] else '',
                        essence=str(row[2]) if row[2] else '',
                        category=category_map_reverse.get(row[3], 'function'),
                        status=status_map_reverse.get(row[4], ''),
                        executor=str(row[8]) if row[8] else '',
                        reason=str(row[9]) if row[9] else '',
                        comments=str(row[10]) if row[10] else '',
                        author=request.user
                    )
                    
                    if row[6]:
                        try:
                            if isinstance(row[6], str):
                                todo.created_date = datetime.strptime(row[6], '%d.%m.%Y').date()
                            else:
                                todo.created_date = row[6]
                        except:
                            pass
                    
                    if row[7]:
                        try:
                            if isinstance(row[7], str):
                                todo.done_date = datetime.strptime(row[7], '%d.%m.%Y').date()
                            else:
                                todo.done_date = row[7]
                            if todo.done_date:
                                todo.status = 'DONE'
                        except:
                            pass
                    
                    todo.save()
                    created_count += 1
                    
                except Exception as e:
                    errors.append(f'Строка {row_idx}: {str(e)}')
            
            message = f'Импортировано {created_count} задач'
            if errors:
                message += f'\nОшибки: {"; ".join(errors[:5])}'
            
            return JsonResponse({'success': True, 'message': message, 'count': created_count})
            
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=400)
    
    return JsonResponse({'success': False, 'error': 'Файл не загружен'}, status=400)


@login_required
def todo_delete(request, pk):
    """Удаление задачи"""
    todo = get_object_or_404(TodoItem, pk=pk)
    
    # Проверка прав: только автор или админ
    if not (request.user.is_superuser or todo.author == request.user):
        return redirect('help:todo_list')
    
    todo.delete()
    return redirect('help:todo_list')