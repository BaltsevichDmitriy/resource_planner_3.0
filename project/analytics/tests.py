import json
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from django.contrib.sessions.middleware import SessionMiddleware
from django.test import RequestFactory

from hardware.models import (
    Facility, Connection, Hardware, Cabinet, Part, Component,
    Manufacturer, ComponentFunction, ComponentDesign
)
from defects.models import Defect  # предположим, что такая модель есть


class AnalyticsTestBase(TestCase):
    """Базовый класс для тестов с подготовкой данных"""
    
    def setUp(self):
        # Создаем пользователя
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        
        # Создаем тестовые данные для hardware
        self.manufacturer = Manufacturer.objects.create(name='Test Manufacturer')
        
        self.function = ComponentFunction.objects.create(name='Test Function')
        self.design = ComponentDesign.objects.create(
            name='Test Design',
            abbreviation='TD'
        )
        
        self.component = Component.objects.create(
            name='Test Component',
            function=self.function,
            design=self.design,
            manufacturer=self.manufacturer
        )
        
        # Создаем структуру: Facility -> Connection -> Hardware -> Cabinet -> Part
        self.facility = Facility.objects.create(
            name='Test Facility',
            abbreviation='TF'
        )
        
        self.connection = Connection.objects.create(
            name='Test Connection',
            abbreviation='TC',
            facility=self.facility
        )
        
        self.hardware = Hardware.objects.create(
            name='Test Hardware',
            abbreviation='TH',
            inventory_number='INV-001',
            connection=self.connection
        )
        
        self.cabinet = Cabinet.objects.create(
            name='Test Cabinet',
            abbreviation='TCH',
            hardware=self.hardware,
            manufacturer=self.manufacturer,
            release_year=2020,
            launch_year=2020
        )
        
        self.part = Part.objects.create(
            name='Test Part',
            component=self.component,
            release_year=2020,
            launch_year=2020,
            cabinet=self.cabinet
        )
        
        # Создаем тестовые дефекты
        self.defect1 = Defect.objects.create(
            part=self.part,
            description='Test defect 1'
        )
        self.defect2 = Defect.objects.create(
            part=self.part,
            description='Test defect 2'
        )
        
        # Инициализируем клиент
        self.client = Client()
        self.client.login(username='testuser', password='testpass123')
        
        # Очищаем сессию перед каждым тестом
        session = self.client.session
        session['selected_items'] = []
        session.save()


class AnalyticsTreeViewTest(AnalyticsTestBase):
    """Тесты для главной страницы аналитики"""
    
    def test_analytics_tree_view_requires_login(self):
        """Проверка, что страница требует авторизации"""
        self.client.logout()
        response = self.client.get(reverse('analytics:analytics-tree'))
        self.assertEqual(response.status_code, 302)  # Redirect to login
        self.assertIn('/login/', response.url)
    
    def test_analytics_tree_view_loads_successfully(self):
        """Проверка успешной загрузки страницы"""
        response = self.client.get(reverse('analytics:analytics-tree'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'analytics/analytics_tree.html')
        
    def test_analytics_tree_view_context(self):
        """Проверка контекста страницы"""
        response = self.client.get(reverse('analytics:analytics-tree'))
        self.assertIn('object_list', response.context)
        self.assertIn('selected_items', response.context)
        self.assertEqual(len(response.context['object_list']), 1)
        self.assertEqual(response.context['object_list'][0], self.facility)
        
    def test_analytics_tree_view_shows_facilities(self):
        """Проверка, что на странице отображаются объекты"""
        response = self.client.get(reverse('analytics:analytics-tree'))
        content = response.content.decode('utf-8')
        self.assertIn(self.facility.abbreviation, content)


class TreeViewsTest(AnalyticsTestBase):
    """Тесты для представлений дерева"""
    
    def test_facility_ul_view(self):
        """Тест представления facility-ul"""
        url = reverse('analytics:facility-ul', kwargs={'pk': self.facility.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'analytics/includes/menu_ul.html')
        self.assertEqual(response.context['object'], self.facility)
        
    def test_facility_li_view(self):
        """Тест представления facility-li"""
        url = reverse('analytics:facility-li', kwargs={'pk': self.facility.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'analytics/includes/menu_li.html')
        
    def test_connection_ul_view(self):
        """Тест представления connection-ul"""
        url = reverse('analytics:connection-ul', kwargs={'pk': self.connection.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        
    def test_hardware_ul_view(self):
        """Тест представления hardware-ul"""
        url = reverse('analytics:hardware-ul', kwargs={'pk': self.hardware.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        
    def test_cabinet_ul_view(self):
        """Тест представления cabinet-ul"""
        url = reverse('analytics:cabinet-ul', kwargs={'pk': self.cabinet.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        
    def test_part_ul_view(self):
        """Тест представления part-ul"""
        url = reverse('analytics:part-ul', kwargs={'pk': self.part.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        
    def test_nonexistent_object(self):
        """Тест запроса несуществующего объекта"""
        url = reverse('analytics:facility-ul', kwargs={'pk': 99999})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)


class SelectionAPITest(AnalyticsTestBase):
    """Тесты для API работы с выбранными элементами"""
    
    def test_add_to_selection_facility(self):
        """Добавление объекта в выделение"""
        response = self.client.post(
            reverse('analytics:add-to-selection'),
            data=json.dumps({'item_type': 'facility', 'item_id': self.facility.pk}),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertEqual(data['count'], 1)
        self.assertIn(f'facility_{self.facility.pk}', data['selected_items'])
        
        # Проверяем, что элемент сохранился в сессии
        session = self.client.session
        self.assertIn(f'facility_{self.facility.pk}', session['selected_items'])
        
    def test_add_to_selection_duplicate(self):
        """Проверка, что дубликаты не добавляются"""
        # Добавляем элемент дважды
        for _ in range(2):
            response = self.client.post(
                reverse('analytics:add-to-selection'),
                data=json.dumps({'item_type': 'facility', 'item_id': self.facility.pk}),
                content_type='application/json'
            )
        
        data = response.json()
        self.assertEqual(data['count'], 1)  # Должен быть только один
        
    def test_add_multiple_items(self):
        """Добавление нескольких элементов разных типов"""
        items = [
            ('facility', self.facility.pk),
            ('connection', self.connection.pk),
            ('hardware', self.hardware.pk),
        ]
        
        for item_type, item_id in items:
            response = self.client.post(
                reverse('analytics:add-to-selection'),
                data=json.dumps({'item_type': item_type, 'item_id': item_id}),
                content_type='application/json'
            )
        
        session = self.client.session
        self.assertEqual(len(session['selected_items']), 3)
        
    def test_remove_from_selection(self):
        """Удаление элемента из выделения"""
        # Сначала добавляем
        self.client.post(
            reverse('analytics:add-to-selection'),
            data=json.dumps({'item_type': 'facility', 'item_id': self.facility.pk}),
            content_type='application/json'
        )
        
        # Затем удаляем
        response = self.client.post(
            reverse('analytics:remove-from-selection'),
            data=json.dumps({'item_type': 'facility', 'item_id': self.facility.pk}),
            content_type='application/json'
        )
        
        data = response.json()
        self.assertTrue(data['success'])
        self.assertEqual(data['count'], 0)
        
        session = self.client.session
        self.assertNotIn(f'facility_{self.facility.pk}', session['selected_items'])
        
    def test_remove_nonexistent_item(self):
        """Удаление несуществующего элемента не вызывает ошибку"""
        response = self.client.post(
            reverse('analytics:remove-from-selection'),
            data=json.dumps({'item_type': 'facility', 'item_id': 99999}),
            content_type='application/json'
        )
        
        data = response.json()
        self.assertTrue(data['success'])
        self.assertEqual(data['count'], 0)
        
    def test_clear_selection(self):
        """Очистка всех выбранных элементов"""
        # Добавляем несколько элементов
        for _ in range(3):
            self.client.post(
                reverse('analytics:add-to-selection'),
                data=json.dumps({'item_type': 'facility', 'item_id': self.facility.pk}),
                content_type='application/json'
            )
        
        # Очищаем
        response = self.client.post(reverse('analytics:clear-selection'))
        data = response.json()
        
        self.assertTrue(data['success'])
        self.assertEqual(data['count'], 0)
        
        session = self.client.session
        self.assertEqual(len(session['selected_items']), 0)
        
    def test_add_to_selection_invalid_data(self):
        """Добавление с неверными данными"""
        response = self.client.post(
            reverse('analytics:add-to-selection'),
            data=json.dumps({'wrong_field': 'value'}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)
        
    def test_add_to_selection_without_login(self):
        """Проверка, что API требует авторизации"""
        self.client.logout()
        response = self.client.post(
            reverse('analytics:add-to-selection'),
            data=json.dumps({'item_type': 'facility', 'item_id': self.facility.pk}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 302)  # Redirect to login


class AnalyzeSelectionTest(AnalyticsTestBase):
    """Тесты для анализа выбранных элементов"""
    
    def setUp(self):
        super().setUp()
        # Добавляем элементы в выделение
        self.client.post(
            reverse('analytics:add-to-selection'),
            data=json.dumps({'item_type': 'facility', 'item_id': self.facility.pk}),
            content_type='application/json'
        )
        self.client.post(
            reverse('analytics:add-to-selection'),
            data=json.dumps({'item_type': 'part', 'item_id': self.part.pk}),
            content_type='application/json'
        )
        
    def test_analyze_selection_success(self):
        """Успешный анализ выбранных элементов"""
        response = self.client.get(reverse('analytics:analyze-selection'))
        data = response.json()
        
        self.assertTrue(data['success'])
        self.assertEqual(data['total_items'], 2)
        self.assertEqual(data['total_defects'], 4)  # 2 дефекта * 2 элемента
        
        # Проверяем структуру ответа
        self.assertIn('items', data)
        self.assertEqual(len(data['items']), 2)
        
        # Проверяем, что элемент с большим количеством дефектов первый
        self.assertEqual(data['items'][0]['type'], 'part')
        self.assertEqual(data['items'][0]['defect_count'], 2)
        
    def test_analyze_selection_empty(self):
        """Анализ пустого выделения"""
        # Очищаем выделение
        self.client.post(reverse('analytics:clear-selection'))
        
        response = self.client.get(reverse('analytics:analyze-selection'))
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertEqual(data['error'], 'Нет выбранных элементов')
        
    def test_analyze_selection_with_invalid_items(self):
        """Анализ с невалидными элементами (должны игнорироваться)"""
        # Добавляем невалидный элемент напрямую в сессию
        session = self.client.session
        session['selected_items'].append('invalid_type_999')
        session.save()
        
        response = self.client.get(reverse('analytics:analyze-selection'))
        data = response.json()
        
        self.assertTrue(data['success'])
        self.assertEqual(data['total_items'], 2)  # Только валидные элементы
        self.assertEqual(data['total_defects'], 4)
        
    def test_analyze_selection_item_counts(self):
        """Проверка корректности подсчета дефектов для разных типов"""
        # Создаем дополнительный дефект для другого типа
        Defect.objects.create(
            part=self.part,
            description='Additional defect'
        )
        
        response = self.client.get(reverse('analytics:analyze-selection'))
        data = response.json()
        
        # Часть должна иметь 3 дефекта
        part_item = next(item for item in data['items'] if item['type'] == 'part')
        self.assertEqual(part_item['defect_count'], 3)
        
    def test_analyze_selection_response_structure(self):
        """Проверка структуры ответа анализа"""
        response = self.client.get(reverse('analytics:analyze-selection'))
        data = response.json()
        
        # Проверяем обязательные поля
        self.assertIn('success', data)
        self.assertIn('items', data)
        self.assertIn('total_items', data)
        self.assertIn('total_defects', data)
        
        # Проверяем структуру каждого элемента
        for item in data['items']:
            self.assertIn('type', item)
            self.assertIn('type_display', item)
            self.assertIn('id', item)
            self.assertIn('name', item)
            self.assertIn('defect_count', item)
            self.assertIsInstance(item['defect_count'], int)


class SessionPersistenceTest(AnalyticsTestBase):
    """Тесты сохранения состояния сессии"""
    
    def test_selected_items_persist_across_requests(self):
        """Проверка, что выбранные элементы сохраняются между запросами"""
        # Добавляем элемент
        self.client.post(
            reverse('analytics:add-to-selection'),
            data=json.dumps({'item_type': 'facility', 'item_id': self.facility.pk}),
            content_type='application/json'
        )
        
        # Делаем другой запрос (например, главную страницу)
        response = self.client.get(reverse('analytics:analytics-tree'))
        
        # Проверяем, что элемент в контексте
        self.assertIn(f'facility_{self.facility.pk}', response.context['selected_items'])
        
    def test_selected_items_in_tree_views(self):
        """Проверка, что выбранные элементы передаются в представления дерева"""
        # Добавляем элемент
        self.client.post(
            reverse('analytics:add-to-selection'),
            data=json.dumps({'item_type': 'facility', 'item_id': self.facility.pk}),
            content_type='application/json'
        )
        
        # Проверяем представление дерева
        url = reverse('analytics:facility-ul', kwargs={'pk': self.facility.pk})
        response = self.client.get(url)
        
        self.assertIn('selected_items', response.context)
        self.assertIn(f'facility_{self.facility.pk}', response.context['selected_items'])


class TemplateRenderingTest(AnalyticsTestBase):
    """Тесты корректности отображения шаблонов"""
    
    def test_checkbox_rendering_in_menu_li(self):
        """Проверка, что чекбокс рендерится в menu_li.html"""
        url = reverse('analytics:facility-li', kwargs={'pk': self.facility.pk})
        response = self.client.get(url)
        content = response.content.decode('utf-8')
        
        self.assertIn('tree-checkbox', content)
        self.assertIn(f'data-type="facility"', content)
        self.assertIn(f'data-id="{self.facility.pk}"', content)
        self.assertIn('handleCheckboxChange', content)
        
    def test_checkbox_rendering_in_menu_ul(self):
        """Проверка, что чекбокс рендерится в menu_ul.html"""
        url = reverse('analytics:facility-ul', kwargs={'pk': self.facility.pk})
        response = self.client.get(url)
        content = response.content.decode('utf-8')
        
        self.assertIn('tree-checkbox', content)
        self.assertIn(f'data-type="facility"', content)
        self.assertIn(f'data-id="{self.facility.pk}"', content)
        
    def test_selected_checkbox_state(self):
        """Проверка, что выбранные чекбоксы отображаются как checked"""
        # Добавляем элемент в выделение
        self.client.post(
            reverse('analytics:add-to-selection'),
            data=json.dumps({'item_type': 'facility', 'item_id': self.facility.pk}),
            content_type='application/json'
        )
        
        url = reverse('analytics:facility-li', kwargs={'pk': self.facility.pk})
        response = self.client.get(url)
        content = response.content.decode('utf-8')
        
        self.assertIn('checked', content)
        
    def test_unselected_checkbox_state(self):
        """Проверка, что невыбранные чекбоксы не имеют атрибута checked"""
        # Убеждаемся, что элемент не выбран
        session = self.client.session
        session['selected_items'] = []
        session.save()
        
        url = reverse('analytics:facility-li', kwargs={'pk': self.facility.pk})
        response = self.client.get(url)
        content = response.content.decode('utf-8')
        
        # Ищем чекбокс без checked
        import re
        checkbox_pattern = f'<input.*?class="tree-checkbox".*?data-id="{self.facility.pk}".*?>'
        match = re.search(checkbox_pattern, content)
        self.assertIsNotNone(match)
        self.assertNotIn('checked', match.group())