from django.urls import path

from . import views

# Test 26 - test_static_pages_as_cbv (статические страницы)
app_name = 'pages'

urlpatterns = [
    path('about/', views.AboutView.as_view(), name='about'),
    path('rules/', views.RulesView.as_view(), name='rules'),
]
# Test 26
