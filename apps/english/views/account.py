from django.contrib.sessions.models import Session
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from apps.english.utils.form import LoginForm
from apps.english import models

def login(request):
    """ 登录页面 """
    # 1. 首先检查用户是否已登录
    if request.session.get('info'):
        # 用户已登录，直接重定向到用户信息页面
        return redirect('/user_info/')

    # 2. 进入页面时返回页面
    if request.method == "GET":
        form = LoginForm()
        return render(request, 'account/login.html', {'form': form})

    # 3. 处理POST登录请求,提交时若出现错误则返回页面并返回信息
    form = LoginForm(request.POST)
    if not form.is_valid():
        return render(request, 'account/login.html', {'form': form})
    user_name = form.cleaned_data.get('name')
    user_password = form.cleaned_data.get('password')

    try:
        with transaction.atomic():
            # 4. 若账户不存在则创建账户
            user = models.User.objects.filter(name=user_name).first()
            if not user:
                user = models.User.objects.create(name=user_name,password=user_password)

            # 5. 检查该账号是否已在其他设备登录
            if user.is_logged_in:
                try:
                    # 检查数据库中保存的session_key是否有效（未过期）
                    Session.objects.get(
                        session_key=user.current_session_key,
                        expire_date__gt=timezone.now()
                    )
                except Session.DoesNotExist:
                    # 6.1 session_key已过期：自动解锁账号
                    user.is_logged_in = False
                    user.current_session_key = None
                    user.save()
                else:
                    # 6.2 session_key有效：拒绝登录（确实在其他设备登录）
                    form.add_error('name', '该账号已在其他设备登录，无法重复登录！')
                    return render(request, 'account/login.html', {'form': form})

            # 6. 检查输入密码是否与账户密码一致
            user = models.User.objects.filter(name=user_name).first()
            if user_password != user.password:
                form.add_error('password', '账户名称或密码不正确')
                return render(request, 'account/login.html', {'form': form})

            # 7. 检测账号是否已经登录
            if user.is_logged_in:
                form.add_error('name', '账户已经在其他设备登录')
                return render(request, 'account/login.html', {'form': form})

            # 8. 生成唯一会话ID
            if not request.session.session_key:
                request.session.create()

            # 9. 更新用户登录状态
            user.is_logged_in = True
            user.current_session_key = request.session.session_key
            user.save()

            # 10. 登录页面,网址生成随机字符串;写到用户的cookie中;再写到session中,保存7天
            request.session['info'] = {
                'id': user.user_id,
                'name': user.name,
                'level': user.level,
            }
            request.session.set_expiry(60 * 60 * 24 * 7)
            request.session.save()
    except Exception as e:
        form.add_error('name', '出现了未知错误')
        return render(request, 'account/login.html', {'form': form})
    return redirect('/user_info/')


def logout(request):
    """ 退出登录 """
    info = request.session.get('info')
    if info:
        # 1. 找到当前用户并清除登录状态
        try:
            with transaction.atomic():
                user = models.User.objects.get(user_id=info.get('id'))
                user.is_logged_in = False
                user.current_session_key = None
                user.save()
        except models.User.DoesNotExist:
            pass

        # 2. 清空当前会话
        del request.session['info']
        request.session.flush()

    return redirect('/login/')


def user_info(request):
    """ 用户个人信息 """
    user = models.User.objects.filter(user_id=request.session['info']['id']).first()
    if not user:
        return render(request, 'error/none_user.html')
    context = {
        'id': user.user_id,
        'name': user.name,
        'level': user.get_level_display(),
    }
    return render(request, 'account/user_info.html', context)


@csrf_exempt
def deactivate(request):
    """ 注销账户 """
    # 进入页面返回html
    if request.method == "GET":
        return render(request, 'account/deactivate.html')

    user_id = request.session['info']['id']

    try:
        # 使用事务确保数据一致性
        with transaction.atomic():
            user = models.User.objects.get(user_id=user_id)

            # 执行删除
            user.delete()

            # 清理用户的session
            del request.session['info']
            request.session.flush()
    except models.User.DoesNotExist:
        return JsonResponse({
            'status': False,
            'error': f"用户 {user_id} 不存在"
        })
    except Exception as e:
        return JsonResponse({
            'status': False,
            'error': f"删除用户时出错: {e}"
        })

    return JsonResponse({
        'status': True,
    })