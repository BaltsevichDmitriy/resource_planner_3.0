#!/usr/bin/env python3
"""
Скрипт для построения структуры каталога в виде дерева
Использование: python tree_structure.py /путь/к/каталогу [output_file.txt]
"""

import os
import sys
from pathlib import Path


def generate_tree_structure(directory, prefix="", is_last=True, max_depth=None, current_depth=0):
    """
    Рекурсивно генерирует структуру каталога в виде дерева
    
    Args:
        directory: путь к каталогу
        prefix: префикс для текущей строки
        is_last: является ли текущий элемент последним на своем уровне
        max_depth: максимальная глубина обхода (None - без ограничений)
        current_depth: текущая глубина
    """
    if max_depth is not None and current_depth > max_depth:
        return []
    
    lines = []
    directory_path = Path(directory)
    
    try:
        # Получаем все элементы в каталоге
        items = sorted(directory_path.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))
        
        for i, item in enumerate(items):
            is_last_item = (i == len(items) - 1)
            
            # Определяем символы для отображения
            if is_last_item:
                current_prefix = "└── "
                next_prefix = prefix + "    "
            else:
                current_prefix = "├── "
                next_prefix = prefix + "│   "
            
            # Добавляем строку с текущим элементом
            if item.is_dir():
                lines.append(f"{prefix}{current_prefix}{item.name}/")
                # Рекурсивно обходим подкаталоги
                sub_lines = generate_tree_structure(
                    item, 
                    prefix=next_prefix, 
                    is_last=is_last_item,
                    max_depth=max_depth,
                    current_depth=current_depth + 1
                )
                lines.extend(sub_lines)
            else:
                lines.append(f"{prefix}{current_prefix}{item.name}")
                
    except PermissionError:
        lines.append(f"{prefix}├── [Нет доступа]")
    except Exception as e:
        lines.append(f"{prefix}├── [Ошибка: {e}]")
    
    return lines


def write_tree_to_file(directory, output_file=None, max_depth=None):
    """
    Записывает структуру каталога в файл
    
    Args:
        directory: путь к каталогу
        output_file: путь к выходному файлу (если None, выводится на экран)
        max_depth: максимальная глубина обхода
    """
    directory_path = Path(directory)
    
    if not directory_path.exists():
        print(f"Ошибка: Каталог '{directory}' не существует!")
        return False
    
    if not directory_path.is_dir():
        print(f"Ошибка: '{directory}' не является каталогом!")
        return False
    
    # Получаем имя корневого каталога
    root_name = directory_path.name
    
    # Генерируем структуру
    lines = [f"{root_name}/"]
    tree_lines = generate_tree_structure(directory_path, max_depth=max_depth)
    lines.extend(tree_lines)
    
    # Формируем итоговый текст
    output_text = "\n".join(lines)
    
    # Выводим или сохраняем
    if output_file:
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(output_text)
            print(f"✓ Структура сохранена в файл: {output_file}")
            return True
        except Exception as e:
            print(f"✗ Ошибка сохранения файла: {e}")
            return False
    else:
        print(output_text)
        return True


def main():
    """Основная функция"""
    if len(sys.argv) < 2:
        print("Использование: python tree_structure.py <путь_к_каталогу> [выходной_файл] [--depth N]")
        print()
        print("Примеры:")
        print("  python tree_structure.py /home/user/project")
        print("  python tree_structure.py /home/user/project structure.txt")
        print("  python tree_structure.py /home/user/project structure.txt --depth 3")
        print("  python tree_structure.py . --depth 2")
        sys.exit(1)
    
    # Парсим аргументы
    directory = sys.argv[1]
    output_file = None
    max_depth = None
    
    # Проверяем аргументы
    i = 2
    while i < len(sys.argv):
        if sys.argv[i] == '--depth' and i + 1 < len(sys.argv):
            try:
                max_depth = int(sys.argv[i + 1])
                i += 2
            except ValueError:
                print(f"Ошибка: глубина должна быть числом, получено '{sys.argv[i + 1]}'")
                sys.exit(1)
        elif not output_file and not sys.argv[i].startswith('--'):
            output_file = sys.argv[i]
            i += 1
        else:
            i += 1
    
    # Выводим информацию
    print(f"Анализ каталога: {directory}")
    if max_depth:
        print(f"Максимальная глубина: {max_depth}")
    print("-" * 50)
    
    # Строим структуру
    success = write_tree_to_file(directory, output_file, max_depth)
    
    if success and output_file:
        # Показываем превью
        print("\nПревью структуры:")
        print("-" * 50)
        try:
            with open(output_file, 'r', encoding='utf-8') as f:
                preview_lines = f.readlines()[:20]
                print(''.join(preview_lines))
                if len(preview_lines) >= 20:
                    print("... (показаны первые 20 строк)")
        except:
            pass
    
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())