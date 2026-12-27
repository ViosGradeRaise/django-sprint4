from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from blog import views as blog_views

# Test 8 - test_custom_err_handlers (шаблоны для страниц с ошибкой)
handler404 = 'blogicum.views.page_not_found'
handler500 = 'blogicum.views.server_error'
# Test 8
# Test 9 - test_custom_err_handlers (шаблоны для пользователей)
urlpatterns = [
    path('admin/', admin.site.urls),
    path(
        'auth/registration/',
        blog_views.registration,
        name='registration',
    ),
    path('auth/', include('django.contrib.auth.urls')),
# Test 26 - test_static_pages_as_cbv (статические страницы подключены)
    path('pages/', include('pages.urls', namespace='pages')),
# Test 26
    path('', include('blog.urls', namespace='blog')),
]
# Test 9

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL, document_root=settings.MEDIA_ROOT,
    )
