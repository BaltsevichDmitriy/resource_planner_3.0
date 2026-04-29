from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Sum, Prefetch
from django.db.models.deletion import ProtectedError
from django.http import HttpResponseRedirect, HttpResponse, JsonResponse
from django.views.generic import (CreateView, DeleteView,
                                  DetailView, ListView, UpdateView)
from django.shortcuts import get_object_or_404, render
from django.urls import reverse_lazy
from qr_code.qrcode.utils import QRCodeOptions

from core.utils import is_htmx
from warehouse.filters import InstrumentFilter, MaterialFilter
from warehouse.forms import (ComponentStorageForm, InstrumentForm,
                             MaterialForm, MaterialStorageForm, StorageForm)
from warehouse.models import (ComponentStorage, Instrument, Material,
                              MaterialStorage, Storage)
from warehouse.utils import get_tree, get_url, get_storage_level

import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from django.contrib.admin.views.decorators import staff_member_required
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.template.loader import render_to_string
import io
from datetime import datetime


def qrcode_view(request, pk):
    storage = get_object_or_404(Storage, pk=pk)
    storage_url = get_url(request, storage)
    internal_storage_urls = [
        (s.name, get_url(request, s)) for s in storage.storage.all()
    ]
    qr_options = QRCodeOptions(size='t', border=6, error_correction='L')
    context = {
        'storage': storage,
        'storage_url': storage_url,
        'internal_storage_urls': internal_storage_urls,
        'qr_options': qr_options,
    }
    return render(request, 'warehouse/storage-qrcode.html', context)


class StorageDetail(DetailView):
    model = Storage

    def get_queryset(self):
        queryset = super().get_queryset()
        materials = MaterialStorage.objects.select_related('material')
        components = ComponentStorage.objects.select_related('component')
        return queryset.select_related('parent_storage').prefetch_related(
            Prefetch('materials', queryset=materials),
            Prefetch('components', queryset=components)
        )

    def get_template_names(self):
        if is_htmx(self.request):
            return ['warehouse/includes/storage_content.html']
        return ['warehouse/storage_detail.html']

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['materialstorage_form'] = MaterialStorageForm()
        context['componentstorage_form'] = ComponentStorageForm()

        if is_htmx(self.request):
            return context

        # Получаем все объекты с нужными полями
        objects = list(Storage.objects.values(
            'pk', 'name', 'parent_storage', 'owner'
        ))
        
        # Добавляем уровень вложенности
        for obj in objects:
            obj['level'] = get_storage_level(obj['pk'])
        
        storage_list, _ = get_tree(
            objects=objects,
            active_pk=context['storage'].pk,
            parent_field='parent_storage'
        )
        
        context['storage_list'] = storage_list
        context['form'] = StorageForm()
        context['active'] = context['storage'].pk
        return context


class StorageList(ListView):
    model = Storage

    def get_context_data(self, **kwargs):
        objects = list(Storage.objects.values(
            'pk', 'name', 'parent_storage', 'owner'
        ))
        
        # Добавляем уровень вложенности
        for obj in objects:
            obj['level'] = get_storage_level(obj['pk'])
        
        storage_list, _ = get_tree(objects, parent_field='parent_storage')
        return {
            'storage_list': storage_list,
            'form': StorageForm(),
        }


class StorageCreate(LoginRequiredMixin, CreateView):
    model = Storage
    form_class = StorageForm
    login_url = reverse_lazy('login')
    success_url = '/warehouse/storage/{id}/li/'

    def form_valid(self, form):
        form.instance.owner = self.request.user.dept
        return super().form_valid(form)


class StorageUpdate(LoginRequiredMixin, UpdateView):
    model = Storage
    form_class = StorageForm
    login_url = reverse_lazy('login')
    success_url = '/warehouse/storage/{id}/name/'
    template_name = 'warehouse/includes/storage_name.html'


class StorageDelete(LoginRequiredMixin, DeleteView):
    model = Storage
    login_url = reverse_lazy('login')
    success_url = reverse_lazy('warehouse:storage-list')

    def form_valid(self, form):
        success_url = self.get_success_url()

        try:
            self.object.delete()
        except ProtectedError:
            return HttpResponse(status=204)

        if is_htmx(self.request):
            return HttpResponse()

        return HttpResponseRedirect(success_url)


class MaterialDetail(DetailView):
    model = Material

    def get_queryset(self):
        amount = MaterialStorage.objects.select_related('storage__owner')
        return Material.objects.annotate(
            total=Sum('amount__amount')
        ).prefetch_related(
            Prefetch('amount', queryset=amount)
        )

    def get_template_names(self):
        if is_htmx(self.request):
            return ['warehouse/includes/material_row.html']
        return ['warehouse/material_detail.html']


class MaterialList(ListView):
    paginate_by = 20
    model = Material

    def get_queryset(self):
        queryset = super().get_queryset().prefetch_related('amount')
        queryset = MaterialFilter(self.request.GET, queryset=queryset).qs
        return queryset.annotate(total=Sum('amount__amount')).order_by('name')

    def get_template_names(self):
        if is_htmx(self.request):
            return ['warehouse/includes/material_table.html']
        return ['warehouse/material_list.html']

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if not is_htmx(self.request):
            context['form'] = MaterialForm()
        return context


class MaterialCreate(LoginRequiredMixin, CreateView):
    model = Material
    form_class = MaterialForm
    login_url = reverse_lazy('login')


class MaterialUpdate(LoginRequiredMixin, UpdateView):
    model = Material
    form_class = MaterialForm
    login_url = reverse_lazy('login')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['is_update'] = True
        return context

    def get_template_names(self):
        if is_htmx(self.request):
            return ['warehouse/includes/material_inline_form.html']
        return ['warehouse/material_form.html']


class MaterialDelete(LoginRequiredMixin, DeleteView):
    model = Material
    login_url = reverse_lazy('login')
    success_url = reverse_lazy('warehouse:material-list')

    def delete(self, request, *args, **kwargs):
        self.object = self.get_object()
        success_url = self.get_success_url()
        self.object.delete()

        if is_htmx(request):
            return HttpResponse()

        return HttpResponseRedirect(success_url)


class InstrumentDetail(DetailView):
    model = Instrument

    def get_queryset(self):
        return super().get_queryset().select_related('owner')

    def get_template_names(self):
        if is_htmx(self.request):
            return ['warehouse/includes/instrument_row.html']
        return ['warehouse/instrument_detail.html']


class InstrumentList(ListView):
    paginate_by = 20
    model = Instrument

    def get_queryset(self):
        queryset = super().get_queryset().select_related('owner')
        queryset = InstrumentFilter(self.request.GET, queryset=queryset).qs
        return queryset.order_by('name')

    def get_template_names(self):
        if is_htmx(self.request):
            return ['warehouse/includes/instrument_table.html']
        return ['warehouse/instrument_list.html']

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if not is_htmx(self.request):
            context['form'] = InstrumentForm()
        return context


class InstrumentCreate(LoginRequiredMixin, CreateView):
    model = Instrument
    form_class = InstrumentForm
    login_url = reverse_lazy('login')

    def get_template_names(self):
        if is_htmx(self.request):
            return ['warehouse/includes/instrument_inline_form.html']
        return super().get_template_names()

    def form_valid(self, form):
        form.instance.owner = self.request.user.dept
        return super().form_valid(form)


class InstrumentUpdate(LoginRequiredMixin, UpdateView):
    model = Instrument
    form_class = InstrumentForm
    login_url = reverse_lazy('login')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['is_update'] = True
        return context

    def get_template_names(self):
        if is_htmx(self.request):
            return ['warehouse/includes/instrument_inline_form.html']
        return ['warehouse/instrument_form.html']


class InstrumentDelete(LoginRequiredMixin, DeleteView):
    model = Instrument
    login_url = reverse_lazy('login')
    success_url = reverse_lazy('warehouse:instrument-list')

    def delete(self, request, *args, **kwargs):
        self.object = self.get_object()
        success_url = self.get_success_url()
        self.object.delete()

        if is_htmx(request):
            return HttpResponse()

        return HttpResponseRedirect(success_url)


class MaterialStorageDetail(DetailView):
    model = MaterialStorage
    queryset = MaterialStorage.objects.select_related('material', 'storage')


class MaterialStorageCreate(LoginRequiredMixin, CreateView):
    model = MaterialStorage
    form_class = MaterialStorageForm
    login_url = reverse_lazy('login')
    success_url = '/warehouse/storage/{storage_id}/material/{id}/'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        storage = get_object_or_404(Storage, pk=self.kwargs['storage_pk'])
        context['storage'] = storage

        return context

    def form_valid(self, form):
        if not hasattr(form.instance, 'storage'):
            storage = get_object_or_404(Storage, pk=self.kwargs['storage_pk'])
            form.instance.storage = storage

        return super().form_valid(form)


class MaterialStorageUpdate(LoginRequiredMixin,
                            UserPassesTestMixin,
                            UpdateView):
    model = MaterialStorage
    form_class = MaterialStorageForm
    login_url = reverse_lazy('login')
    success_url = '/warehouse/storage/{storage_id}/material/{id}/'

    def test_func(self):
        user = self.request.user
        return (user.is_superuser
                or user.dept == self.get_object().storage.owner)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        storage = get_object_or_404(Storage, pk=self.kwargs['storage_pk'])
        context['storage'] = storage
        context['is_update'] = True

        return context


class MaterialStorageDelete(LoginRequiredMixin,
                            UserPassesTestMixin,
                            DeleteView):
    model = MaterialStorage
    login_url = reverse_lazy('login')

    def test_func(self):
        user = self.request.user
        return (user.is_superuser
                or user.dept == self.get_object().storage.owner)

    def delete(self, request, *args, **kwargs):
        self.object = self.get_object()
        self.object.delete()
        return HttpResponse()


class ComponentStorageDetail(DetailView):
    model = ComponentStorage
    queryset = ComponentStorage.objects.select_related(
        'component__manufacturer',
        'storage'
    )


class ComponentStorageCreate(LoginRequiredMixin, CreateView):
    model = ComponentStorage
    form_class = ComponentStorageForm
    login_url = reverse_lazy('login')
    success_url = '/warehouse/storage/{storage_id}/component/{id}/'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        storage = get_object_or_404(Storage, pk=self.kwargs['storage_pk'])
        context['storage'] = storage

        return context

    def form_valid(self, form):
        if not hasattr(form.instance, 'storage'):
            storage = get_object_or_404(Storage, pk=self.kwargs['storage_pk'])
            form.instance.storage = storage

        return super().form_valid(form)


class ComponentStorageUpdate(LoginRequiredMixin,
                             UserPassesTestMixin,
                             UpdateView):
    model = ComponentStorage
    form_class = ComponentStorageForm
    login_url = reverse_lazy('login')
    success_url = '/warehouse/storage/{storage_id}/component/{id}/'

    def test_func(self):
        user = self.request.user
        return (user.is_superuser
                or user.dept == self.get_object().storage.owner)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        storage = get_object_or_404(Storage, pk=self.kwargs['storage_pk'])
        context['storage'] = storage
        context['is_update'] = True

        return context


class ComponentStorageDelete(LoginRequiredMixin,
                             UserPassesTestMixin,
                             DeleteView):
    model = ComponentStorage
    login_url = reverse_lazy('login')

    def test_func(self):
        user = self.request.user
        return (user.is_superuser
                or user.dept == self.get_object().storage.owner)

    def delete(self, request, *args, **kwargs):
        self.object = self.get_object()
        self.object.delete()
        return HttpResponse()


def storage_li_view(request, pk):
    storage = get_object_or_404(Storage.objects.all(), pk=pk)
    context = {
        'storage': storage,
        'form': StorageForm(),
    }
    return render(request, 'warehouse/includes/storage_li.html', context)


def storage_name_view(request, pk):
    template_name = 'warehouse/includes/storage_update_success.html'
    storage = get_object_or_404(Storage.objects.all(), pk=pk)
    context = {'storage': storage}
    return render(request, template_name, context)


def material_select_view(request):
    context = {'material_list': Material.objects.all()}
    return render(request, 'warehouse/includes/material_select.html', context)


@login_required
def material_create_modal(request):
    if request.method == 'POST':
        form = MaterialForm(request.POST, request.FILES)

        if form.is_valid():
            material = form.save()
            return render(
                request,
                'warehouse/includes/material_create_success_modal.html',
                context={'material': material}
            )

    else:
        form = MaterialForm()

    return render(
        request,
        'warehouse/includes/material_form_modal.html',
        context={'form': form}
    )


@staff_member_required
def export_storage_to_excel(request, pk):
    """Экспорт стеллажа и его содержимого в Excel"""
    storage = get_object_or_404(Storage, pk=pk)
    
    # Получаем имя файла из GET параметра или используем название стеллажа
    filename = request.GET.get('filename', storage.name)
    import re
    filename = re.sub(r'[\\/*?:"<>|]', '', filename).strip()
    if not filename:
        filename = storage.name
    
    # Получаем все дочерние элементы
    shelves = storage.storage.all().prefetch_related(
        'components__component',
        'materials__material'
    )
    
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"{storage.name[:31]}"
    
    # Стили
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="0d6efd", end_color="0d6efd", fill_type="solid")
    header_alignment = Alignment(horizontal="center", vertical="center")
    cell_alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
    thin_border = Border(
        left=Side(style='thin'), right=Side(style='thin'),
        top=Side(style='thin'), bottom=Side(style='thin')
    )
    
    # Заголовки
    headers = [
        'Стеллаж/Полка', 'Тип содержимого', 'Наименование',
        'Производитель/Артикул', 'Инв. номер', 'Количество', 'Ед. измерения'
    ]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment
        cell.border = thin_border
    
    row = 2
    for shelf in shelves:
        for comp in shelf.components.all():
            ws.cell(row=row, column=1, value=shelf.name).border = thin_border
            ws.cell(row=row, column=2, value='Запчасть').border = thin_border
            ws.cell(row=row, column=3, value=comp.component.name).border = thin_border
            ws.cell(row=row, column=4, value=f"{comp.component.manufacturer or ''} {comp.component.type or ''}".strip()).border = thin_border
            ws.cell(row=row, column=5, value=comp.inventory_number or '').border = thin_border
            ws.cell(row=row, column=6, value=comp.amount).border = thin_border
            ws.cell(row=row, column=7, value='шт').border = thin_border
            for col in range(1, 8):
                ws.cell(row=row, column=col).alignment = cell_alignment
            row += 1
        
        for mat in shelf.materials.all():
            ws.cell(row=row, column=1, value=shelf.name).border = thin_border
            ws.cell(row=row, column=2, value='Материал').border = thin_border
            ws.cell(row=row, column=3, value=mat.material.name).border = thin_border
            ws.cell(row=row, column=4, value=mat.material.article_number or '').border = thin_border
            ws.cell(row=row, column=5, value=mat.inventory_number or '').border = thin_border
            ws.cell(row=row, column=6, value=mat.amount).border = thin_border
            ws.cell(row=row, column=7, value=mat.material.measurement_unit).border = thin_border
            for col in range(1, 8):
                ws.cell(row=row, column=col).alignment = cell_alignment
            row += 1
    
    # Настройка ширины колонок
    ws.column_dimensions['A'].width = 25
    ws.column_dimensions['B'].width = 15
    ws.column_dimensions['C'].width = 35
    ws.column_dimensions['D'].width = 25
    ws.column_dimensions['E'].width = 18
    ws.column_dimensions['F'].width = 12
    ws.column_dimensions['G'].width = 12
    
    # Лист с инструкцией
    ws_instruction = wb.create_sheet("Инструкция")
    ws_instruction['A1'] = "Инструкция по импорту данных"
    ws_instruction['A1'].font = Font(bold=True, size=14)
    ws_instruction.column_dimensions['A'].width = 60
    
    # Формируем имя файла
    from urllib.parse import quote
    safe_filename = f"{filename}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    encoded_filename = quote(safe_filename)
    
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    # Пробуем разные форматы для разных браузеров
    response['Content-Disposition'] = f"attachment; filename=\"{safe_filename}\"; filename*=utf-8''{encoded_filename}"
    response['Content-Type'] = 'application/octet-stream'
    response['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    response['Pragma'] = 'no-cache'
    response['Expires'] = '0'
    
    wb.save(response)
    return response


@staff_member_required
def import_storage_preview(request, pk):
    """Предпросмотр импорта (модальное окно с подтверждением)"""
    storage = get_object_or_404(Storage, pk=pk)
    
    context = {
        'storage': storage,
        'storage_name': storage.name,
    }
    
    html = render_to_string('warehouse/includes/import_confirm_modal.html', context, request=request)
    return JsonResponse({'html': html})

#/////////////////////////////
@staff_member_required
@require_http_methods(["POST"])
def import_storage_from_excel(request, pk):
    """Импорт данных в стеллаж из Excel с полной заменой"""
    storage = get_object_or_404(Storage, pk=pk)
    
    if not request.FILES.get('excel_file'):
        return JsonResponse({'success': False, 'error': 'Файл не выбран'}, status=400)
    
    excel_file = request.FILES['excel_file']
    
    if not excel_file.name.endswith(('.xlsx', '.xls')):
        return JsonResponse({'success': False, 'error': 'Поддерживаются только файлы Excel (.xlsx, .xls)'}, status=400)
    
    try:
        wb = openpyxl.load_workbook(io.BytesIO(excel_file.read()))
        ws = wb.active
        
        # Получаем существующие полки
        existing_shelves = {shelf.name: shelf for shelf in storage.storage.all()}
        
        # Словарь для отслеживания созданных/обновлённых полок
        processed_shelves = set()
        updated_count = 0
        errors = []
        
        # Сначала собираем все данные из файла
        import_data = {}
        for row_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            shelf_name = row[0]
            content_type = row[1]
            item_name = row[2]
            manufacturer_info = row[3]
            inventory_number = row[4] or ''
            amount = row[5]
            unit = row[6]
            
            if not shelf_name or not item_name:
                continue
            
            if shelf_name not in import_data:
                import_data[shelf_name] = {'components': [], 'materials': [], 'instruments': []}
            
            if content_type == 'Запчасть':
                import_data[shelf_name]['components'].append({
                    'name': item_name,
                    'manufacturer_info': manufacturer_info,
                    'inventory_number': inventory_number,
                    'amount': int(amount) if amount else 0
                })
            elif content_type == 'Материал':
                import_data[shelf_name]['materials'].append({
                    'name': item_name,
                    'article_number': manufacturer_info,
                    'inventory_number': inventory_number,
                    'amount': float(amount) if amount else 0,
                    'unit': unit
                })
            elif content_type == 'Инструмент':
                import_data[shelf_name]['instruments'].append({
                    'name': item_name,
                    'type': manufacturer_info,
                    'inventory_number': inventory_number
                })
        
        # Обрабатываем каждую полку из файла
        for shelf_name, data in import_data.items():
            # Получаем или создаём полку
            if shelf_name in existing_shelves:
                shelf = existing_shelves[shelf_name]
            else:
                shelf = Storage.objects.create(
                    name=shelf_name,
                    parent_storage=storage,
                    owner=storage.owner
                )
            
            processed_shelves.add(shelf_name)
            
            # Очищаем содержимое полки (НО НЕ УДАЛЯЕМ САМУ ПОЛКУ)
            shelf.components.all().delete()
            shelf.materials.all().delete()
            
            # Создаём запчасти
            from hardware.models import Component
            for comp_data in data['components']:
                # Пробуем найти запчасть по имени
                component = Component.objects.filter(name=comp_data['name']).first()
                if not component:
                    # Если не нашли, пробуем поискать по части имени
                    component = Component.objects.filter(name__icontains=comp_data['name']).first()
                if not component:
                    errors.append(f'Запчасть "{comp_data["name"]}" не найдена в базе')
                    continue
                
                ComponentStorage.objects.create(
                    storage=shelf,
                    component=component,
                    inventory_number=comp_data['inventory_number'],
                    amount=comp_data['amount']
                )
                updated_count += 1
            
            # Создаём материалы
            from warehouse.models import Material
            for mat_data in data['materials']:
                material = Material.objects.filter(name=mat_data['name']).first()
                if not material:
                    errors.append(f'Материал "{mat_data["name"]}" не найден в базе')
                    continue
                
                MaterialStorage.objects.create(
                    storage=shelf,
                    material=material,
                    inventory_number=mat_data['inventory_number'],
                    amount=mat_data['amount']
                )
                updated_count += 1
            
            # Создаём инструменты
            from warehouse.models import Instrument
            for inst_data in data['instruments']:
                instrument = Instrument.objects.filter(
                    name=inst_data['name'],
                    owner=storage.owner
                ).first()
                if not instrument:
                    errors.append(f'Инструмент "{inst_data["name"]}" не найден в базе')
                    continue
                
                if inst_data['inventory_number']:
                    instrument.inventory_number = inst_data['inventory_number']
                if inst_data['type']:
                    instrument.type = inst_data['type']
                instrument.save()
                updated_count += 1
        
        # Удаляем полки, которые были в базе, но отсутствуют в файле
        for shelf_name, shelf in existing_shelves.items():
            if shelf_name not in processed_shelves:
                # Перед удалением очищаем содержимое
                shelf.components.all().delete()
                shelf.materials.all().delete()
                # Проверяем, есть ли у полки дочерние элементы
                if not shelf.storage.exists():
                    shelf.delete()
                else:
                    errors.append(f'Полка "{shelf_name}" не удалена (есть вложенные элементы)')
        
        message = f'Импорт завершён. Обработано {updated_count} позиций'
        if errors:
            message += f'\nПредупреждения: {"; ".join(errors[:5])}'
        
        return JsonResponse({'success': True, 'message': message})
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JsonResponse({'success': False, 'error': str(e)}, status=400)