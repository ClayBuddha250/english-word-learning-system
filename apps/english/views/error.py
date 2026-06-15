from django.shortcuts import render


def index_404(request):
    """页面不存在"""
    context = {
        'error_msg': request.GET.get('error_msg', None),
        'check_msgs': request.GET.get('check_msgs', None),
    }
    return render(request, 'error/base_error.html', context)