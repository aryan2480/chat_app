"""
ADD THESE TO YOUR settings.py FILE
=====================================

1. Add 'app' to INSTALLED_APPS:
"""

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'app',  # Add this line
]

"""
2. Make sure TEMPLATES has APP_DIRS set to True:
"""

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,  # This should be True
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

"""
3. Add login URL for @login_required decorator:
"""

LOGIN_URL = 'login'

"""
4. For development, you can use SQLite (default). For production, configure your database.
"""
