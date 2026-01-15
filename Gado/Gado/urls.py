from django.contrib import admin
from django.urls import path, include, re_path
from django.conf import settings
from django.conf.urls.static import static
from django.views.static import serve
from coreapp.views import error_404, error_500

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('coreapp.urls')),
    path('homeuser/', include('usersapp.urls')),
    path('products/', include('productapp.urls')),
    path('orders/', include('ordersapp.urls')),
    path('loans/', include('loadapp.urls')),
    path('owner/', include('adminapp.urls')),
    path('api/', include('api.urls')),
    path('anylizes/', include('anylizesapp.urls')),
    path('expenses/', include('qarashad.urls')),
    path('messages/', include('messageapp.urls')),
    path('ai/', include('aiapp.urls')),
]

if settings.DEBUG:
    urlpatterns += [
        re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
        re_path(r'^static/(?P<path>.*)$', serve, {'document_root': settings.STATIC_ROOT}),
    ]

handler404 = error_404
handler500 = error_500
