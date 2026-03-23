from ._base import *
import os
import sys
from pathlib import Path

DEBUG = True

# Для Windows используем SQLite
if sys.platform == 'win32':
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }
    print("⚠️ Используется SQLite для разработки на Windows")
else:
    # Для Linux/Docker используем PostgreSQL
    DATABASES = {
        'default': env.db(),
    }

LOGGING['root']['level'] = 'DEBUG'