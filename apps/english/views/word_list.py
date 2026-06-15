from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from openpyxl import load_workbook
from django.db.models import Case, When, Value, IntegerField, Q, Prefetch
from django.db.models.functions import Length

from common.utils import get_word_by_pos

from apps.english import models
from apps.english.utils.pagination import Pagination
from apps.english.utils.form import WordForm
from apps.english.decorators.user_access_control import admin_required


def word_list(request):
    """ 单词列表 """

    # 获取搜索框的数据
    search_data = request.GET.get("q", "")

    # 初始化 queryset 为 Word 模型的全查询集并挑选出指定的Word集
    queryset = models.Word.objects.all()

    if search_data:
        # 创建查询条件：同时搜索拼写和释义
        query = Q(spelling__contains=search_data) | Q(meaning__contains=search_data)

        # 获取匹配的查询集
        queryset = queryset.filter(query)

        # 添加自定义排序字段
        queryset = queryset.annotate(
            # 排序优先级：
            # 1. 拼写以搜索词开头 -> 优先级 1
            # 2. 拼写包含搜索词但不是开头 -> 优先级 2
            # 3. 释义包含搜索词 -> 优先级 3
            search_priority=Case(
                # 拼写以搜索词开头
                When(spelling__startswith=search_data, then=Value(1)),
                # 拼写包含搜索词但不是开头
                When(spelling__contains=search_data, then=Value(2)),
                # 释义包含搜索词
                When(meaning__contains=search_data, then=Value(3)),
                default=Value(4),
                output_field=IntegerField(),
            ),
            # 添加一个字段用于二级排序：拼写长度（短的在前）
            spelling_length=Length('spelling')
        ).order_by('search_priority', 'spelling_length', 'spelling')

    # 分页前进行预取
    user_id = request.session['info']['id']

    # 使用Prefetch控制查询的字段，减少数据传输
    queryset = queryset.prefetch_related(
        Prefetch(
            'meanings',
            queryset=models.WordMeaning.objects.only('word', 'pos_type', 'definition'),
            to_attr='prefetched_meanings'
        )
    )

    # 获取显示的单词
    page_object = Pagination(request=request, queryset=queryset, page_size=10)

    # 批量获取用户学习记录（一次性查询，而不是在循环中每次查询）
    page_word_ids = [word.word_id for word in page_object.page_queryset]
    user_records_dict = {}

    if page_word_ids:  # 只有在有单词时才查询
        user_records = models.UserWordStudyRecord.objects.filter(
            user_id=user_id,
            word_id__in=page_word_ids
        )
        user_records_dict = {record.word_id: record for record in user_records}

    # 从WordMeaning模型中获取词性映射
    # PART_OF_SPEECH_CHOICES 是一个列表，格式为 [('adj', '形容词'), ('n', '名词'), ...]
    pos_choices = dict(models.WordMeaning.PART_OF_SPEECH_CHOICES)

    user_word_list = []
    word_data_list = []
    for word_data in page_object.page_queryset:
        word_id = word_data.word_id

        # 从字典中获取用户学习记录
        word_record = user_records_dict.get(word_id)

        if word_record:
            correct_count = word_record.correct_count
            wrong_count = word_record.wrong_count
            total_count = correct_count + wrong_count

            user_word_list.append(
                {
                    'word_id': word_id,
                    'correct_count': {
                        'value': correct_count,
                        'name': '正确次数',
                        'itemStyle': {'color': '#91cc75'}
                    } if correct_count > 0 else '',
                    'wrong_count': {
                        'value': wrong_count,
                        'name': '错误次数',
                        'itemStyle': {'color': '#F56C6C'}
                    } if wrong_count > 0 else '',
                    'none': {
                        'value': 1,
                        'name': '无数据',
                        'itemStyle': {'color': '#909399'}
                    } if total_count <= 0 else '',
                    'rate': f'{int(correct_count / total_count * 100)}%' if total_count > 0 else '无数据',
                }
            )
        else:
            user_word_list.append(
                {
                    'word_id': word_id,
                    'none': {
                        'value': 1,
                        'name': '无数据',
                        'itemStyle': {'color': '#909399'}
                    },
                    'rate': '无数据',
                }
            )

        # 使用预取的数据，不触发新的数据库查询
        meanings = []
        prefetched_meanings = getattr(word_data, 'prefetched_meanings', [])

        for meaning in prefetched_meanings:
            # 获取词性对应原型变形
            pos_word = get_word_by_pos(meaning.word.spelling, meaning.pos_type)

            # 从CHOICES映射中获取中文词性
            chinese_pos = pos_choices.get(meaning.pos_type, meaning.pos_type)
            meanings.append({
                'pos_word': pos_word,
                'pos_type': meaning.pos_type,
                'chinese_pos': chinese_pos,
                'definition': meaning.definition
            })

        # 4. 获取单词音频,优先使用美音,都没有则设置为None
        audio_us_str = str(word_data.audio_us) if word_data.audio_us is not None else ""
        audio_uk_str = str(word_data.audio_uk) if word_data.audio_uk is not None else ""

        # 将单词信息整合为JSON列表
        word_data_list.append(
            {
                'word_id': word_id,
                'spelling': word_data.spelling,
                'phonetic': word_data.phonetic,
                'audio_us': audio_us_str,
                'audio_uk': audio_uk_str,
                'meaning': word_data.meaning,  # 原始释义字符串
                'meanings': meanings,  # 结构化释义列表
            }
        )


    # 要上传的内容
    context = {
        'word_data_list': word_data_list,
        'user_word_list': user_word_list,
        'page_string': page_object.html(),
        'add_word': WordForm(),
        'search_data': search_data,
    }

    return render(request, 'word_list/list.html', context)


@admin_required
@csrf_exempt
def word_add(request):
    """ 添加单词 """
    # 只接收POST请求
    if request.method == 'GET':
        form = WordForm()
        form.add_error('spelling', '仅接受POST请求')
        return JsonResponse({'status': False, 'error': form.errors})

    # 检查POST表单输入是否有效
    form = WordForm(request.POST)
    if not form.is_valid():
        return JsonResponse({'status': False, 'error': form.errors})

    # 从表单获取清洗后的数据
    cleaned_data = form.cleaned_data
    spelling = cleaned_data.get('spelling', '').strip()
    phonetic = cleaned_data.get('phonetic', '').strip()

    # 检查(拼写,发音)是否已存在（不区分大小写）
    try:
        # 使用事务确保数据一致性
        with transaction.atomic():
            existing_word = models.Word.objects.filter(spelling__iexact=spelling,phonetic=phonetic).first()
            if existing_word:
                form.add_error('spelling', "单词已存在")
                return JsonResponse({
                    'status': False,
                    'error': form.errors,
                })

            # 表单数据
            word_instance = form.save(commit=False)

            # 自动转换拼写为小写存储
            word_instance.spelling = word_instance.spelling.lower()

            # 保存到数据库
            word_instance.save()
    except Exception as e:
        return JsonResponse({
            'status': False,
            'error': e
        })

    # 返回成功响应
    return JsonResponse({
        'status': True,
    })


@admin_required
@csrf_exempt
def word_adds(request):
    """ 批量添加单词 """
    # 从 request 的 FILES 属性中获取名为 "exc" 的上传文件对象
    file_object = request.FILES.get("exc")
    if not file_object:
        return JsonResponse({'status': False, 'error': '未检测到文件'})

    # 由openpyxl打开读取文件
    try:
        wb = load_workbook(file_object)
    except Exception as e:
        # 如果不是有效的Excel文件，重定向到部门列表页面
        return JsonResponse({'status': False, 'error': '文件格式不正确'})

    # 获取工作簿中的第一个工作表
    sheet = wb.worksheets[0]

    # 检查标题行是否为(序号,单词,注音,释义)
    # 获取第一行（标题行）的单元格值
    title_cells = [cell.value for cell in sheet[1]]
    # 定义期望的标题行内容
    expected_titles = ["序号", "单词", "注音", "释义"]
    # 检查标题行是否与期望的格式匹配
    if title_cells != expected_titles:
        # 如果格式不匹配，重定向到部门列表页面
        return JsonResponse({'status': False, 'error': '数据格式不正确'})

    try:
        # 使用事务确保数据一致性
        with transaction.atomic():
            # 使用 iter_rows 方法遍历工作表的每一行，从第2行开始（跳过标题行）
            count = 0
            create_count = 0
            for row in sheet.iter_rows(min_row=2):
                # 获取单词拼写
                spelling = row[1].value
                # 获取单词读音
                phonetic = row[2].value
                # 获取单词意义
                meaning = row[3].value
                # 若数据不存在则创建
                if not models.Word.objects.filter(spelling__iexact=spelling,phonetic=phonetic).exists():
                    models.Word.objects.create(spelling=spelling, phonetic=phonetic, meaning=meaning)
                    create_count += 1
                count += 1
    except Exception as e:
        return JsonResponse({'status': False, 'error': e})

    # 返回确认
    return JsonResponse({'status': True, 'create_count': create_count, 'count': count})


@admin_required
@csrf_exempt
def word_delete(request):
    """ 删除单词 """
    # 查询是否存在对应uid的单词
    word_id = request.POST.get('uid')
    try:
        # 使用事务确保数据一致性
        with transaction.atomic():
            word = models.Word.objects.filter(word_id=word_id).first()
            if not word:
                # 若不存在则返回错误
                return JsonResponse({'status': False, 'error': '删除单词不存在'})

            word.delete()
    except Exception as e:
        return JsonResponse({'status': False, 'error': e})

    return JsonResponse({'status': True})


@csrf_exempt
def word_get(request):
    """ 获取数据 """
    word_id = request.POST.get('uid')
    word = models.Word.objects.filter(word_id=word_id).first()
    if not word:
        return JsonResponse({'status': False, 'error': '未查询到单词信息'})

    # 字典化对象
    word_dict = {
        "spelling": word.spelling,
        "phonetic": word.phonetic,
        "meaning": word.meaning,
    }

    return JsonResponse({'status': True, 'data': word_dict})


@admin_required
@csrf_exempt
def word_edit(request):
    """ 编辑 """
    try:
        # 使用事务确保数据一致性
        with transaction.atomic():
            # 检查输入是否有效(编辑时对象一定存在)
            word_object = models.Word.objects.filter(word_id=request.GET.get('uid')).first()
            form = WordForm(request.POST, instance=word_object)
            if not form.is_valid():
                return JsonResponse({'status': False, 'error': form.errors})

            # 保存修改
            form.save()
    except Exception as e:
        return JsonResponse({'status': False, 'error': e})

    return JsonResponse({'status': True})
