from django.shortcuts import render

# Test 8 - test_custom_err_handlers (шаблоны для страниц с ошибкой)
def csrf_failure(request, reason=''):
    return render(request, 'pages/403csrf.html', status=403)


def page_not_found(request, exception):
    return render(request, 'pages/404.html', status=404)


def server_error(request):
    return render(request, 'pages/500.html', status=500)
# Test 8
