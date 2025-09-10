
from django.contrib import admin
from django.urls import path
from core.views import home, expensive, api_time, sw, no_cache

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', home, name='home'),
    path('expensive/', expensive, name='expensive'),
    path('api/time/', api_time, name='api_time'),
    path('sw.js', sw, name='sw'),
    path('no-cache/', no_cache, name='no_cache'),
]
