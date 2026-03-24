from django import forms
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from analytics.models import ComparisonSet
from django.utils.timezone import localtime


class ComparisonSetSaveForm(forms.ModelForm):
    """Форма для сохранения набора выбранных элементов"""
    
    class Meta:
        model = ComparisonSet
        fields = ['name', 'is_public']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Группа параметров',
                'autofocus': True
            }),
            'is_public': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }
        labels = {
            'name': _('Название набора'),
            'is_public': _('Общий доступ'),
        }
        help_texts = {
            'is_public': _('Если включено, набор доступен всем пользователям'),
        }
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        # Устанавливаем placeholder с датой
        default_name = f"Группа параметров {localtime(timezone.now()).strftime('%d.%m.%Y %H:%M')}"
        self.fields['name'].widget.attrs['placeholder'] = default_name
    
    def clean_name(self):
        name = self.cleaned_data.get('name')
        if name:
            # Если имя не введено, используем дефолтное
            if not name.strip():
                name = f"Группа параметров {timezone.now().strftime('%d.%m.%Y %H:%M')}"
            
            # Проверяем уникальность имени для пользователя (если не общий доступ)
            if self.instance and self.instance.pk:
                exists = ComparisonSet.objects.filter(
                    name=name,
                    user=self.user,
                    is_public=False
                ).exclude(pk=self.instance.pk).exists()
            else:
                exists = ComparisonSet.objects.filter(
                    name=name,
                    user=self.user,
                    is_public=False
                ).exists()
            
            if exists:
                raise forms.ValidationError(
                    _('У вас уже есть набор с таким названием')
                )
        return name