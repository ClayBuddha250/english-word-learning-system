from django.shortcuts import redirect
from django.utils.deprecation import MiddlewareMixin
from django.http import HttpResponseForbidden, JsonResponse


class PermissionMiddleware(MiddlewareMixin):
    """
    智能权限中间件(需要在 登录信息拦截器 之后进行)
    根据视图函数上的装饰器标记检查权限
    """

    def process_view(self, request, view_func, view_args, view_kwargs):
        # 获取视图函数所需的权限等级
        required_level = getattr(view_func, 'required_level', None)

        # 如果没有设置权限要求，则跳过检查
        if required_level is None:
            return None

        # 获取用户等级
        user_level = request.session['info'].get('level', 1)

        # 检查权限
        if user_level < required_level:
            # 权限不足的处理
            if self._is_ajax(request):
                return JsonResponse({
                    'status': False,
                    'user_level_error': '权限不足，请联系管理员',
                }, status=403)
            return redirect('/404/?error_msg=没有访问此路径的权限')

        return None

    def _is_ajax(self, request):
        """判断是否为AJAX请求"""
        return request.headers.get('X-Requested-With') == 'XMLHttpRequest'