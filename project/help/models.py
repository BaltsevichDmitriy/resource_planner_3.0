from django.db import models
from django.urls import reverse
from django.utils.text import slugify
from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils import timezone

User = get_user_model()


class TodoItem(models.Model):
    STATUS_CHOICES = [
        ('', '---'),
        ('TODO', 'TODO'),
        ('DONE', 'DONE'),
    ]
    
    CATEGORY_CHOICES = [
        ('function', 'Функционал'),
        ('design', 'Эстетика'),
        ('content', 'Наполнение'),
    ]
    
    CATEGORY_COLORS = {
        'function': '#0d6efd',  # синий
        'design': '#6f42c1',    # фиолетовый
        'content': '#198754',    # зеленый
    }
    
    # Основные поля
    page = models.CharField(max_length=200, verbose_name='Страница')
    essence = models.TextField(verbose_name='Суть')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, blank=True, default='', verbose_name='Статус')
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='function', verbose_name='Категория')
    
    # Даты
    created_date = models.DateField(auto_now_add=True, verbose_name='Придумано')
    done_date = models.DateField(null=True, blank=True, verbose_name='Сделано')
    
    # Авторы
    author = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='todo_created', verbose_name='Автор идеи')
    executor = models.CharField(max_length=200, blank=True, default='', verbose_name='Исполнитель')
    
    # Дополнительные поля
    reason = models.TextField(blank=True, verbose_name='ЗАЧЕМ')
    comments = models.TextField(blank=True, verbose_name='Примечания')
    
    # История редактирования
    essence_edited_at = models.DateTimeField(null=True, blank=True)
    essence_edited_by = models.CharField(max_length=200, blank=True)
    reason_edited_at = models.DateTimeField(null=True, blank=True)
    reason_edited_by = models.CharField(max_length=200, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_date', 'id']
        verbose_name = 'Задача'
        verbose_name_plural = 'Задачи'
    
    def __str__(self):
        return f'#{self.id} - {self.page}'
    
    def get_category_color(self):
        return self.CATEGORY_COLORS.get(self.category, '#6c757d')
    
    def get_category_display(self):
        return dict(self.CATEGORY_CHOICES).get(self.category, '')

class Category(models.Model):
    """Раздел документации (верхний уровень)"""
    name = models.CharField(max_length=100, verbose_name='Название')
    slug = models.SlugField(unique=True, verbose_name='URL')
    order = models.IntegerField(default=0, verbose_name='Порядок')
    icon = models.CharField(max_length=50, blank=True, verbose_name='Иконка', 
                            help_text='Emoji или HTML код иконки')

    class Meta:
        ordering = ['order', 'name']
        verbose_name = 'Раздел'
        verbose_name_plural = 'Разделы'

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('help:category_list', kwargs={'category_slug': self.slug})


class Article(models.Model):
    """Статья документации"""
    category = models.ForeignKey(Category, on_delete=models.CASCADE, 
                                 related_name='articles', verbose_name='Раздел')
    parent = models.ForeignKey('self', on_delete=models.CASCADE, 
                               null=True, blank=True, related_name='children',
                               verbose_name='Родительская статья')
    title = models.CharField(max_length=200, verbose_name='Заголовок')
    slug = models.SlugField(verbose_name='URL')
    content = models.TextField(verbose_name='Содержание')
    order = models.IntegerField(default=0, verbose_name='Порядок')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Создано')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Обновлено')
    is_published = models.BooleanField(default=True, verbose_name='Опубликовано')

    class Meta:
        ordering = ['order', 'title']
        unique_together = ['category', 'slug']
        verbose_name = 'Статья'
        verbose_name_plural = 'Статьи'

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('help:article_detail', kwargs={
            'category_slug': self.category.slug,
            'article_slug': self.slug
        })

    @property
    def breadcrumb(self):
        """Хлебные крошки"""
        crumbs = []
        current = self
        while current:
            crumbs.insert(0, current)
            current = current.parent
        return crumbs