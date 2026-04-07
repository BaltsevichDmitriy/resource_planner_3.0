from django.contrib import admin
from django.contrib.auth import get_user_model
from django.utils.safestring import mark_safe

# Пробуем импортировать Summernote
try:
    from django_summernote.admin import SummernoteModelAdmin
    SUMMERNOTE_AVAILABLE = True
except ImportError:
    SUMMERNOTE_AVAILABLE = False
    SummernoteModelAdmin = admin.ModelAdmin

from .models import Category, Article, TodoItem

User = get_user_model()


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'order', 'slug']
    list_editable = ['order']
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ['name']


if SUMMERNOTE_AVAILABLE:
    @admin.register(Article)
    class ArticleAdmin(SummernoteModelAdmin):
        summernote_fields = ('content',)
        list_display = ['title', 'category', 'parent', 'order', 'is_published', 'updated_at']
        list_editable = ['order', 'is_published']
        list_filter = ['category', 'is_published', 'parent']
        search_fields = ['title', 'content']
        prepopulated_fields = {'slug': ('title',)}
        autocomplete_fields = ['parent']
        readonly_fields = ['created_at', 'updated_at']
        fieldsets = (
            ('Основное', {
                'fields': ('category', 'parent', 'title', 'slug', 'order', 'is_published')
            }),
            ('Содержание', {
                'fields': ('content',),
                'classes': ('wide',)
            }),
            ('Метаданные', {
                'fields': ('created_at', 'updated_at'),
                'classes': ('collapse',)
            }),
        )
else:
    @admin.register(Article)
    class ArticleAdmin(admin.ModelAdmin):
        list_display = ['title', 'category', 'parent', 'order', 'is_published', 'updated_at']
        list_editable = ['order', 'is_published']
        list_filter = ['category', 'is_published', 'parent']
        search_fields = ['title', 'content']
        prepopulated_fields = {'slug': ('title',)}
        autocomplete_fields = ['parent']
        readonly_fields = ['created_at', 'updated_at']
        fieldsets = (
            ('Основное', {
                'fields': ('category', 'parent', 'title', 'slug', 'order', 'is_published')
            }),
            ('Содержание', {
                'fields': ('content',),
                'classes': ('wide',)
            }),
            ('Метаданные', {
                'fields': ('created_at', 'updated_at'),
                'classes': ('collapse',)
            }),
        )


@admin.register(TodoItem)
class TodoItemAdmin(admin.ModelAdmin):
    list_display = ['id', 'page', 'status', 'created_date', 'done_date', 'author', 'executor']
    list_filter = ['status', 'created_date', 'page']
    search_fields = ['page', 'essence', 'reason', 'comments']
    readonly_fields = ['created_date', 'author', 'essence_edited_at', 'essence_edited_by', 
                       'reason_edited_at', 'reason_edited_by']
    
    fieldsets = (
        ('Основное', {
            'fields': ('page', 'essence', 'status', 'executor')
        }),
        ('Дополнительно', {
            'fields': ('reason', 'comments', 'done_date')
        }),
        ('Авторы', {
            'fields': ('author',),
            'classes': ('collapse',)
        }),
        ('История редактирования', {
            'fields': ('essence_edited_at', 'essence_edited_by', 'reason_edited_at', 'reason_edited_by'),
            'classes': ('collapse',)
        }),
    )
    
    def save_model(self, request, obj, form, change):
        if not obj.pk:
            obj.author = request.user
        else:
            if 'essence' in form.changed_data:
                obj.essence_edited_by = request.user.get_full_name() or request.user.username
            if 'reason' in form.changed_data:
                obj.reason_edited_by = request.user.get_full_name() or request.user.username
        super().save_model(request, obj, form, change)
    
    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        if not request.user.is_superuser and obj and obj.author != request.user:
            restricted_fields = ['page', 'essence', 'reason', 'comments', 'status', 'done_date']
            for field in restricted_fields:
                if field in form.base_fields:
                    form.base_fields[field].disabled = True
        return form
    
    def get_readonly_fields(self, request, obj=None):
        readonly = super().get_readonly_fields(request, obj)
        if obj and obj.author != request.user and not request.user.is_superuser:
            return readonly + ('author', 'created_date')
        return readonly