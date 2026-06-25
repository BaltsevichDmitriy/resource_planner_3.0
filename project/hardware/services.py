from django.db import transaction

from hardware.models import Cabinet, Part


@transaction.atomic
def copy_part_tree(part, target_cabinet, parent_part=None):
    """Copy a part and all nested parts into the target cabinet."""
    copied_part = Part.objects.create(
        name=part.name,
        component=part.component,
        release_year=part.release_year,
        launch_year=part.launch_year,
        cabinet=target_cabinet,
        part=parent_part,
        comment=part.comment,
    )

    for child in part.parts.all():
        copy_part_tree(child, target_cabinet, copied_part)

    return copied_part


@transaction.atomic
def copy_cabinet(cabinet, target_hardware, include_parts=True, parts=None):
    copied_cabinet = Cabinet.objects.create(
        name=cabinet.name,
        abbreviation=cabinet.abbreviation,
        name_ptc=cabinet.name_ptc,
        location=cabinet.location,
        hardware=target_hardware,
        manufacturer=cabinet.manufacturer,
        series=cabinet.series,
        type=cabinet.type,
        release_year=cabinet.release_year,
        launch_year=cabinet.launch_year,
    )

    if include_parts:
        parts = parts or cabinet.parts.filter(part__isnull=True)
        for part in parts:
            copy_part_tree(part, copied_cabinet)

    return copied_cabinet


@transaction.atomic
def copy_parts_to_cabinet(parts, target_cabinet):
    copied_parts = []
    for part in parts:
        copied_parts.append(copy_part_tree(part, target_cabinet))
    return copied_parts


def get_part_tree_names(part):
    names = [part.name]
    for child in part.parts.all():
        names.extend(get_part_tree_names(child))
    return names
