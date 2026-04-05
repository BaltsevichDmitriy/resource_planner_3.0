from django.contrib import admin
from django_summernote.admin import SummernoteModelAdmin
from .models import Category, Article


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'order', 'slug']
    list_editable = ['order']
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ['name']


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