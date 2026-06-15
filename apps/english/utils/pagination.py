"""
自定义分页组件

使用方法:
1. 实例化 Pagination 类
2. 通过 html() 方法获取分页 HTML
"""
import copy

from django.utils.safestring import mark_safe


class Pagination(object):
    """
    分页组件类

    用于生成分页数据和分页HTML组件
    """

    def __init__(self, request, queryset, page_param="page", page_size=5, plus=2):
        """
        初始化分页组件

        Args:
            request: 用户请求对象，用于获取当前分页参数
            queryset: 查询数据集
            page_param: URL 中分页参数的名称，默认为 "page"
            page_size: 每页显示的数据量，默认为 5
            plus: 左右各额外显示的可切换页码的数量，默认为2
        """
        # 0. 初步处理数据集
        # 判断数据集是否为空
        if queryset is None:
            # 数据集为空则报错
            raise Exception('queryset is None')

        # 1. 计算总分页数量
        # 获取查询数据集的总记录数
        total_count = queryset.count()
        # 通过divmod计算总页数：商(total_page_count)和余数(div)
        # 先假设能整除，总页数 = 总记录数 // 每页显示数
        total_page_count, div = divmod(total_count, page_size)
        # 如果不能整除（余数不为0），则需要多一页显示剩余记录
        if div != 0:
            total_page_count += 1
        # 处理总页数小于1的情况（没有数据时），确保最小为1页
        if total_page_count < 1:
            total_page_count = 1
        # 将计算得到的总页数保存为实例变量
        self.total_page_count = total_page_count

        # 2. 处理URL查询参数
        # 深拷贝请求的GET参数字典，以便修改而不影响原请求
        query_dict = copy.deepcopy(request.GET)
        # 允许修改该参数字典（Django的QueryDict默认不可变）
        query_dict._mutable = True
        # 保存参数字典和分页参数名称为实例变量
        self.query_dict = query_dict
        self.page_param = page_param

        # 3. 获取并验证当前页码
        # 从GET参数中获取当前页码，默认为"1"
        page = request.GET.get(self.page_param, "1")
        # 检查页码是否为十进制数字字符串
        if page.isdecimal():
            # 转换为整数
            page = int(page)
            # 如果页码超过最大页数，则设置为最大页数
            if page > total_page_count:
                page = total_page_count
        else:
            # 如果页码不是有效数字，默认设置为第1页
            page = 1
        # 保存当前页码、每页大小和左右额外显示页码数
        self.page = page
        self.page_size = page_size
        self.plus = plus

        # 4. 计算当前页的数据切片范围
        # 计算当前页在数据集中的起始索引：(页码-1) * 每页数量
        self.start = (self.page - 1) * self.page_size
        # 计算结束索引：起始索引 + 每页数量
        self.end = self.start + self.page_size

        # 5. 获取当前页的数据
        # 通过切片从查询集中获取当前页的数据范围[start, end)
        self.page_queryset = queryset[self.start:self.end]

    def html(self):
        """
        生成分页HTML

        Returns:
            str: 渲染后的分页HTML代码组件
        """
        # 计算出应该显示的页码
        # 计算出显示的第一个页码start_page,和显示的最后一个页码end_page
        start_page = self.page - self.plus if self.page > self.plus else 1
        end_page = self.page + self.plus if self.page + self.plus < self.total_page_count else self.total_page_count
        # 总显示的页面数量应该为2 * plus + 1,若start_page < 0则增加end_page码号,反之亦然,最后约束start_page一定大于0,end_page一定小于total_page_count
        sum_page = end_page - start_page
        if sum_page < 2 * self.plus + 1:
            if start_page == 1:
                end_page += 2 * self.plus - sum_page
                if end_page > self.total_page_count:
                    end_page = self.total_page_count
            elif end_page == self.total_page_count:
                start_page -= 2 * self.plus - sum_page
                if start_page < 1:
                    start_page = 1

        # 生成页码,传给前端
        page_str_list = []

        # 首页
        self.query_dict.setlist(self.page_param, [1])
        page_str_list.append('<li><a href="?{}" aria-label="Previous"><span aria-hidden="true">《《《</span></a></li>'.format(
            self.query_dict.urlencode()
        ))

        # 上一页
        self.query_dict.setlist(self.page_param, [self.page - 1 if self.page > 1 else 1])
        prev = '<li><a href="?{}" aria-label="Previous"><span aria-hidden="true">«</span></a></li>'.format(
            self.query_dict.urlencode()
        )
        page_str_list.append(prev)

        # 中间页
        for i in range(start_page, end_page + 1):
            ele = ''
            self.query_dict.setlist(self.page_param, [i])
            if i == self.page:
                ele = '<li class="active"><a href="?{}">{}</a></li>'.format(self.query_dict.urlencode(), i)
            else:
                ele = '<li><a href="?{}">{}</a></li>'.format(self.query_dict.urlencode(), i)
            page_str_list.append(ele)

        # 下一页
        self.query_dict.setlist(self.page_param, [self.page + 1 if self.page < self.total_page_count else self.total_page_count])
        prev = '<li><a href="?{}" aria-label="Next"><span aria-hidden="true">»</span></a></li>'.format(
            self.query_dict.urlencode()
        )
        page_str_list.append(prev)

        # 尾页
        self.query_dict.setlist(self.page_param, [self.total_page_count])
        page_str_list.append(
            '<li><a href="?{}" aria-label="Previous"><span aria-hidden="true">》》》</span></a></li>'.format(
                self.query_dict.urlencode()
            ))

        return mark_safe("".join(page_str_list))
