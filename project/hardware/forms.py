from django import forms
from django.forms import ModelForm, NumberInput, TextInput

from hardware.models import Cabinet, Component, Hardware, Manufacturer, Part
from hardware.services import get_part_tree_names


class ComponentForm(ModelForm):
    class Meta:
        model = Component
        fields = '__all__'


class ManufacturerForm(ModelForm):
    class Meta:
        model = Manufacturer
        fields = '__all__'
        widgets = {
            'name': TextInput(
                attrs={
                    'placeholder': 'Введите наименование..',
                    'autofocus': '',
                }
            ),
        }


class PartForm(ModelForm):
    class Meta:
        model = Part
        fields = '__all__'
        widgets = {
            'name': TextInput(attrs={'placeholder': 'Услов. обозначение'}),
            'part': TextInput(attrs={'type': 'hidden'}),
            'cabinet': TextInput(attrs={'type': 'hidden'}),
            'release_year': NumberInput(attrs={'placeholder': 'Год выпуска'}),
            'launch_year': NumberInput(attrs={'placeholder': 'Год ввода'}),
            'comment': TextInput(attrs={'placeholder': 'Комментарий'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            field.widget.attrs['aria-describedby'] = f'validation-{self[field_name].id_for_label}'  # noqa (E501)


class CabinetForm(ModelForm):
    field_order = ['abbreviation', 'name']

    class Meta:
        model = Cabinet
        fields = '__all__'
        widgets = {
            'name': TextInput(attrs={'placeholder': 'Наименование'}),
            'abbreviation': TextInput(attrs={'placeholder': 'Опер. наименование'}),  # noqa (E501)
            'hardware': TextInput(attrs={'type': 'hidden'}),
            'series': TextInput(attrs={'placeholder': 'Серия'}),
            'type': TextInput(attrs={'placeholder': 'Тип'}),
            'release_year': NumberInput(attrs={'placeholder': 'Год выпуска'}),
            'launch_year': NumberInput(attrs={'placeholder': 'Год ввода'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            field.widget.attrs['aria-describedby'] = f'validation-{self[field_name].id_for_label}'  # noqa (E501)


class HardwareChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        connection = obj.connection
        facility = connection.facility if connection else None
        prefix = ''
        if facility and connection:
            prefix = f'{facility.abbreviation} / {connection.abbreviation} / '
        return f'{prefix}{obj.name}'


class CabinetCopyForm(forms.Form):
    target_hardware = HardwareChoiceField(
        label='Куда скопировать шкаф',
        queryset=Hardware.objects.select_related('connection__facility'),
    )
    include_parts = forms.BooleanField(
        label='Копировать комплектующие',
        required=False,
        initial=True,
    )
    parts = forms.ModelMultipleChoiceField(
        label='Комплектующие',
        queryset=Part.objects.none(),
        required=False,
        widget=forms.CheckboxSelectMultiple,
    )

    def __init__(self, *args, **kwargs):
        self.cabinet = kwargs.pop('cabinet')
        super().__init__(*args, **kwargs)
        self.fields['parts'].queryset = self.cabinet.parts.filter(
            part__isnull=True
        ).select_related('component')

        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'
        self.fields['include_parts'].widget.attrs['class'] = 'form-check-input'
        self.fields['parts'].widget.attrs['class'] = ''

    def clean(self):
        cleaned_data = super().clean()
        target_hardware = cleaned_data.get('target_hardware')
        include_parts = cleaned_data.get('include_parts')
        parts = cleaned_data.get('parts')
        if not target_hardware:
            return cleaned_data

        target_cabinet = Cabinet.objects.filter(
            hardware=target_hardware,
            abbreviation=self.cabinet.abbreviation,
        ).first()
        cleaned_data['target_cabinet'] = target_cabinet
        if not target_cabinet:
            return cleaned_data

        if not parts:
            raise forms.ValidationError(
                'В выбранном оборудовании уже есть такой шкаф. '
                'Выберите комплектующие, которые нужно скопировать в него.'
            )

        if not include_parts:
            raise forms.ValidationError(
                'Для существующего шкафа нужно включить копирование '
                'комплектующих и выбрать, что добавить.'
            )

        names = []
        for part in parts:
            names.extend(get_part_tree_names(part))
        existing_names = Part.objects.filter(
            cabinet=target_cabinet,
            name__in=names,
        ).values_list('name', flat=True)
        existing_names = list(existing_names)
        if existing_names:
            raise forms.ValidationError(
                'В целевом шкафу уже есть комплектующие с такими '
                f'обозначениями: {", ".join(existing_names)}.'
            )

        return cleaned_data

    def get_target_cabinet(self):
        target_hardware = self['target_hardware'].value()
        if not target_hardware:
            return None
        return Cabinet.objects.filter(
            hardware_id=target_hardware,
            abbreviation=self.cabinet.abbreviation,
        ).first()

    def get_part_choices_context(self):
        target_cabinet = self.get_target_cabinet()
        existing_names = set()
        if target_cabinet:
            existing_names = set(
                Part.objects.filter(
                    cabinet=target_cabinet,
                ).values_list('name', flat=True)
            )

        selected_values = self['parts'].value() or []
        selected_values = {str(value) for value in selected_values}
        choices = []
        for part in self.fields['parts'].queryset:
            part_names = get_part_tree_names(part)
            conflicts = sorted(existing_names.intersection(part_names))
            choices.append({
                'part': part,
                'conflicts': conflicts,
                'exists': bool(conflicts),
                'selected': str(part.pk) in selected_values,
            })
        return choices
