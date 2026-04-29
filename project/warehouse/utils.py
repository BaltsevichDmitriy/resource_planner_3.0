from django.urls import reverse
from warehouse.models import Storage


def get_storage_level(storage_id, objects_cache=None):
    """
    Определяет уровень вложенности места хранения
    """
    if objects_cache is None:
        objects_cache = {obj['pk']: obj for obj in Storage.objects.values('pk', 'parent_storage')}
    
    level = 0
    current_id = storage_id
    while current_id and current_id in objects_cache:
        current_id = objects_cache[current_id].get('parent_storage')
        if current_id:
            level += 1
    return level


def get_tree(objects, parent_pk=None, active_pk=None, parent_field='parent_storage', level=0):
    """
    Строит дерево с уровнем вложенности
    """
    tree = []
    for obj in objects:
        if obj.get(parent_field) == parent_pk:
            obj['level'] = level
            children, has_active = get_tree(objects, obj['pk'], active_pk, parent_field, level + 1)
            if children:
                obj['children'] = children
            obj['show'] = has_active or obj['pk'] == active_pk
            tree.append(obj)
    
    return tree, any([obj['show'] for obj in tree])


def get_url(request, storage: Storage) -> str:
    return request.build_absolute_uri(
        reverse('warehouse:storage-detail', kwargs={'pk': storage.pk})
    )