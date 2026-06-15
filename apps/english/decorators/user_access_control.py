def require_level(level):
    """
    装饰器工厂：生成标记视图所需权限等级的装饰器

    参数：
        level (int): 所需的权限等级，数值越高代表权限越大

    返回：
        function: 装饰器函数，用于包装视图函数

    示例：
        @require_level(2)
        def admin_page():
            pass
    """

    def decorator(view_func):
        """
        实际的装饰器函数

        参数：
            view_func (function): 被装饰的视图函数

        返回：
            function: 添加了required_level属性后的原视图函数
        """
        # 在视图函数上添加required_level属性，存储所需权限等级
        view_func.required_level = level
        # 返回修改后的视图函数
        return view_func

    return decorator

# 预定义的装饰器 - 为常见权限等级提供快速访问

# 管理员权限装饰器（等级2）
admin_required = require_level(2)
"""
管理员权限装饰器快捷方式
权限等级：2
使用：@admin_required
"""