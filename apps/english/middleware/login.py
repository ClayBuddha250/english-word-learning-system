from django.shortcuts import redirect
from django.urls import resolve, Resolver404
from django.utils.deprecation import MiddlewareMixin

from apps.english import models


class LoginStatusCheckMiddleware(MiddlewareMixin):
    """
    登录信息拦截器
    用于拦截未登录用户访问网站,并处理登录信息失效用户
    """

    def process_request(self, request):
        # 1. 获取用户登录信息和当前路径
        info_dict = request.session.get('info')
        path_info = request.path_info

        # 2. 处理未登录用户
        if not info_dict:
            # 2.1 登录页面直接放行
            if path_info in ["/login/"]:
                return None
            # 2.2 非登录页面跳转到登录页
            else:
                return redirect("/login/")

        # 3. 处理已登录用户（session中有info）
        try:
            # 3.1 获取数据库中的用户信息
            user_object = models.User.objects.get(user_id=info_dict['id'])

            # 3.2 校验session_key一致性（核心：处理多设备/过期场景）
            if user_object.current_session_key != request.session.session_key:
                # 3.2.1 重置用户登录状态（解锁账号）
                user_object.is_logged_in = False
                user_object.current_session_key = None
                user_object.save()

                # 3.2.2 清空当前session并跳转登录页
                del request.session['info']
                request.session.flush()
                return redirect('/login/')

        except models.User.DoesNotExist:
            # 3.3 用户不存在：清空session并跳转登录页
            del request.session['info']
            request.session.flush()
            return redirect('/login/')

        # 4. 路径合法性校验
        try:
            resolve(path_info)
        except Resolver404:
            # 4.1 无效路径跳转到404页
            return redirect('/404/?error_msg=您访问的路径不存在')

        # 5. 所有校验通过，放行请求
        return None

    # def process_request(self, request):
    #     # 获取用户登录信息
    #     info_dict = request.session.get('info')
    #
    #     # 获取用户当前路径
    #     path_info = request.path_info
    #
    #     # 检测用户是否拥有登录信息
    #     if not info_dict:
    #         # 若用户未拥有登录信息
    #         # 检测用户是否在登录页面
    #         if path_info in ["/login/"]:
    #             # 若在登录页面则不处理
    #             return None
    #         else:
    #             # 若不在登录页面则跳转登录页面
    #             return redirect("/login/")
    #
    #     # 若用户拥有登录信息
    #     try:
    #         # 获取用户
    #         user_object = models.User.objects.get(user_id=info_dict['id'])
    #
    #         # 比对当前拥有登录信息的用户与对应用户在数据库中的session_key
    #         if user_object.current_session_key != request.session.session_key:
    #             # 如果session_key不匹配(数据库的session_key已过期)
    #             # 重置用户数据库中的状态
    #             user_object.is_logged_in = False
    #             user_object.current_session_key = None
    #             user_object.save()
    #
    #             # 清空当前登录用户的登录信息并返回登录界面
    #             del request.session['info']
    #             request.session.flush()
    #             return redirect('/login/')
    #     except models.User.DoesNotExist:
    #         # 若未获取到用户,则清理用户登录信息并返回登录页面
    #         del request.session['info']
    #         request.session.flush()
    #         return redirect('/login/')
    #
    #     print("用户登录")
    #
    #     # 检测其路径是否存在
    #     try:
    #         # 尝试解析当前路径
    #         resolve(path_info)
    #     except Resolver404:
    #         # 如果路径未定义，重定向到404页
    #         return redirect('/404/?error_msg=您访问的路径不存在')
    #
    #     # 若路径存在则不处理
    #     return None

    def process_response(self, request, response):
        return response


#
# class TestMiddleware(MiddlewareMixin):
#     """ 不使用中间件，仅演示 """
#     """
#     客户端请求
#     ↓
# process_request (中间件1) → 如果返回HttpResponse，直接返回
#     ↓
# process_request (中间件2) → 如果返回HttpResponse，直接返回
#     ↓
# ...
#     ↓
# process_view (中间件1) → 如果返回HttpResponse，直接返回
#     ↓
# process_view (中间件2) → 如果返回HttpResponse，直接返回
#     ↓
# 视图函数
#     |   ↑
#     |  process_exception (如果视图抛出异常)
#     ↓
# process_template_response (如果响应是TemplateResponse)
#     ↓
# process_response (中间件2)
#     ↓
# process_response (中间件1)
#     ↓
# 返回给客户端
# """
#
#     def __init__(self, get_response):
#         """
#         中间件初始化方法 - Django 1.10+ 新式写法
#
#         作用：
#         - 初始化中间件实例
#         - 保存 get_response 参数，这是一个可调用对象，代表下一个中间件或视图函数
#         - 通常用于执行一次性设置，如加载配置、初始化组件等
#
#         参数：
#         get_response: 可调用对象，Django请求处理链中的下一个处理器
#
#         调用时机：
#         - 在Django启动时，为每个中间件创建单个实例
#         - 只会在服务器启动时调用一次，不是每次请求都调用
#         """
#         super().__init__(get_response)
#         self.get_response = get_response
#         # 可以在这里执行一次性初始化
#         self.some_setting = "初始化配置"
#
#     def __call__(self, request):
#         """
#         中间件核心调用方法 - Django 1.10+ 新式写法
#
#         作用：
#         - 处理HTTP请求的入口点
#         - 在请求处理前可以执行预处理
#         - 调用下一个中间件或视图
#         - 在响应返回前可以执行后处理
#
#         参数：
#         request: HttpRequest对象，包含请求的所有信息
#
#         返回：
#         HttpResponse对象
#
#         执行流程：
#         请求 → 中间件1.__call__() → 中间件2.__call__() → 视图 → 中间件2响应处理 → 中间件1响应处理 → 响应
#         """
#         # 1. 请求预处理（在视图执行前）
#         print(f"处理请求: {request.method} {request.path}")
#
#         # 2. 调用下一个中间件或视图函数
#         response = self.get_response(request)
#
#         # 3. 响应后处理（在视图执行后）
#         print(f"返回响应: {response.status_code}")
#
#         return response
#
#     def process_request(self, request):
#         """
#         请求预处理方法 - 旧式写法（但仍可兼容使用）
#
#         作用：
#         - 在路由匹配前对请求进行预处理
#         - 可以修改request对象
#         - 可以返回HttpResponse来短路处理链（跳过后续中间件和视图）
#
#         参数：
#         request: HttpRequest对象
#
#         返回：
#         - None: 继续执行后续中间件
#         - HttpResponse: 直接返回响应，跳过后续处理
#
#         典型应用：
#         - 用户认证检查
#         - 请求日志记录
#         - IP白名单/黑名单检查
#         - 请求参数预处理
#         """
#         # 示例：检查用户是否登录
#         if not request.user.is_authenticated and request.path != '/login/':
#             return redirect('/login/')
#
#         # 返回None表示继续处理
#         return None
#
#     def process_view(self, request, view_func, view_args, view_kwargs):
#         """
#         视图预处理方法
#
#         作用：
#         - 在调用视图函数之前执行
#         - 可以访问将要执行的视图函数及其参数
#         - 可以返回HttpResponse来跳过视图执行
#
#         参数：
#         request: HttpRequest对象
#         view_func: 将要调用的视图函数
#         view_args: 传递给视图的位置参数元组
#         view_kwargs: 传递给视图的关键字参数字典
#
#         返回：
#         - None: 继续执行视图函数
#         - HttpResponse: 直接返回响应，跳过视图
#
#         典型应用：
#         - 细粒度权限检查
#         - CSRF保护
#         - 视图级别的缓存检查
#         - 记录特定的视图访问
#         """
#         # 示例：检查用户是否有权限访问特定视图
#         if view_func.__name__ == 'admin_panel' and not request.user.is_staff:
#             return HttpResponseForbidden("无权限访问")
#
#         return None
#
#     def process_exception(self, request, exception):
#         """
#         异常处理方法
#
#         作用：
#         - 当视图函数抛出异常时调用
#         - 可以捕获和处理异常
#         - 可以返回自定义的错误响应
#
#         参数：
#         request: 触发异常的HttpRequest对象
#         exception: 抛出的异常对象
#
#         返回：
#         - None: 异常继续向上传播
#         - HttpResponse: 返回自定义错误响应
#
#         典型应用：
#         - 记录异常日志
#         - 返回友好的错误页面
#         - 异常监控和报警
#         - 数据库连接重试
#         """
#         # 示例：处理数据库连接异常
#         if isinstance(exception, DatabaseError):
#             # 记录异常
#             logger.error(f"数据库错误: {exception}")
#
#             # 返回自定义错误页面
#             return HttpResponseServerError("数据库服务暂时不可用，请稍后重试")
#
#         return None
#
#     def process_template_response(self, request, response):
#         """
#         模板响应处理方法
#
#         作用：
#         - 在视图返回TemplateResponse对象时调用
#         - 可以修改响应上下文或模板
#         - 在响应渲染为最终HTML前执行
#
#         参数：
#         request: HttpRequest对象
#         response: TemplateResponse对象
#
#         返回：
#         TemplateResponse对象
#
#         典型应用：
#         - 向所有模板添加全局上下文变量
#         - 修改模板名称
#         - 添加额外的模板数据
#         - A/B测试的模板选择
#         """
#         # 只有TemplateResponse才需要处理
#         if hasattr(response, 'render') and callable(response.render):
#             # 示例：向所有模板添加用户信息
#             response.context_data['current_user'] = request.user
#             response.context_data['site_name'] = "我的网站"
#
#             # 示例：修改模板
#             if request.user.is_mobile:
#                 response.template_name = response.template_name.replace('.html', '_mobile.html')
#
#         return response
#
#     def process_response(self, request, response):
#         """
#         响应后处理方法 - 旧式写法
#
#         作用：
#         - 在所有中间件处理完成后执行
#         - 视图返回响应后，发送给客户端前执行
#         - 可以修改响应内容、头部等
#
#         参数：
#         request: HttpRequest对象
#         response: HttpResponse对象
#
#         返回：
#         HttpResponse对象（可以返回原始响应或修改后的响应）
#
#         典型应用：
#         - 添加HTTP响应头
#         - 压缩响应内容
#         - 设置Cookies
#         - 响应日志记录
#         - 内容安全策略(CSP)设置
#         """
#         # 示例：添加自定义响应头
#         response['X-Custom-Header'] = 'Custom-Value'
#         response['X-Request-ID'] = getattr(request, 'request_id', 'unknown')
#
#         # 示例：记录响应日志
#         logger.info(f"响应: {request.method} {request.path} - {response.status_code}")
#
#         # 必须返回响应对象
#         return response
