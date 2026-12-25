"""Local development settings."""
from .base import *  # noqa: F401,F403

DEBUG = True

# In development Django's runserver serves static files, so WhiteNoise is not needed.
MIDDLEWARE = [m for m in MIDDLEWARE if "whitenoise" not in m]
