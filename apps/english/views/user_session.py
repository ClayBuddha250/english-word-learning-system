from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import render,redirect
from django.db.models import Case, When, Value, IntegerField, Q, Prefetch
from django.db.models.functions import Length
from django.views.decorators.csrf import csrf_exempt

from apps.english import models
from apps.english.utils.pagination import Pagination
from common.utils import get_word_by_pos


def session_list(request):
    """ 会话列表 """
    # 1. 获取用户
    user_id = request.session['info']['id']
    user_object = models.User.objects.filter(user_id=user_id).first()
    if user_object is None:
        return redirect('/404/')

    # 2. 获取会话列表
    user_study_session_objects = models.UserStudySession.objects.filter(user=user_object).order_by('-created_at')

    # 3. 获取搜索框的数据并处理列表
    search_data = request.GET.get("q", "")
    if search_data:
        # 创建查询条件：搜索时间
        query = Q(created_at__contains=search_data)

        # 获取匹配的查询集
        user_study_session_objects = user_study_session_objects.filter(query)

        # 添加自定义排序字段
        user_study_session_objects = user_study_session_objects.annotate(
            # 排序优先级：
            # 1. 拼写以搜索词开头 -> 优先级 1
            # 2. 拼写包含搜索词但不是开头 -> 优先级 2
            # 3. 默认 -> 优先级 3
            search_priority=Case(
                # 拼写以搜索词开头
                When(created_at__startswith=search_data, then=Value(1)),
                # 拼写包含搜索词但不是开头
                When(created_at__contains=search_data, then=Value(2)),
                default=Value(3),
                output_field=IntegerField(),
            ),
        ).order_by('search_priority')

    # 3. 分页
    page_object = Pagination(request=request, queryset=user_study_session_objects, page_size=5)

    # 4. 创建上下文
    context = {
        'session_list': page_object.page_queryset,
        'page_string': page_object.html(),
        'search_data': search_data,
    }

    return render(request, 'user_session/list.html', context)


@csrf_exempt
def session_delete(request):
    """ 删除会话 """
    # 获取输入
    user_id = request.session['info']['id']
    session_id = request.POST.get('uid', "none")
    if session_id == "none":
        return JsonResponse({
            'status': False,
            'error': "未找到会话"
        })

    try:
        # 以事务执行
        with transaction.atomic():
            # 获取用户对象
            user_object = models.User.objects.filter(user_id=user_id).first()
            if user_object is None:
                return JsonResponse({
                    'status': False,
                    'error': "未找到用户"
                })

            # 获取会话实例
            session_object = models.UserStudySession.objects.filter(session_id=session_id, user=user_object).first()
            if session_object is None:
                return JsonResponse({
                    'status': False,
                    'error': "当前会话与执行删除的用户不匹配"
                })

            # 删除会话
            session_object.delete()
    except Exception as e:
        return JsonResponse({
            'status': False,
            'error': e
        })

    return JsonResponse({
        'status': True,
    })


def result(request):
    """ 数据结算界面 """
    # 1. 获取会话id
    id = request.GET.get('id', None)
    if id is None:
        return redirect('/404/')

    # 2. 获取用户数据(为了防止用户通过会话id查看其他用户的会话)
    user_object = models.User.objects.filter(user_id=request.session['info']['id']).first()
    if user_object is None:
        return redirect('/404/')

    # 3. 获取会话数据
    user_study_session_object = models.UserStudySession.objects.filter(
        user=user_object,
        session_id=id
    ).first()
    if user_study_session_object is None:
        return redirect('/404/')

    # 4. 获取会话单词数据
    study_list_word_item_object = models.StudyListWordItem.objects.filter(
        study_list=user_study_session_object
    ).select_related('word')  # 添加select_related预取Word数据

    if not study_list_word_item_object.exists():  # 使用exists()检查查询集是否为空
        return redirect('/404/')

    # 5. 根据搜索内容获取查询集
    search_data = request.GET.get("q", "")
    if search_data:
        # 创建查询条件：通过外键访问Word的字段
        query = Q(word__spelling__contains=search_data) | Q(word__meaning__contains=search_data)

        # 获取匹配的查询集
        study_list_word_item_object = study_list_word_item_object.filter(query)

        # 添加自定义排序字段
        study_list_word_item_object = study_list_word_item_object.annotate(
            # 排序优先级：
            # 1. 拼写以搜索词开头 -> 优先级 1
            # 2. 拼写包含搜索词但不是开头 -> 优先级 2
            # 3. 释义包含搜索词 -> 优先级 3
            search_priority=Case(
                # 拼写以搜索词开头
                When(word__spelling__startswith=search_data, then=Value(1)),
                # 拼写包含搜索词但不是开头
                When(word__spelling__contains=search_data, then=Value(2)),
                # 释义包含搜索词
                When(word__meaning__contains=search_data, then=Value(3)),
                default=Value(4),
                output_field=IntegerField(),
            ),
            # 添加一个字段用于二级排序：拼写长度（短的在前）
            spelling_length=Length('word__spelling')
        ).order_by('search_priority', 'spelling_length', 'word__spelling')

    # 6. 分页数据
    page_object = Pagination(request=request, queryset=study_list_word_item_object, page_size=10)

    queryset = page_object.page_queryset.prefetch_related(
        Prefetch(
            'word__meanings',
            queryset=models.WordMeaning.objects.only('meaning_id', 'pos_type', 'definition'),
            to_attr='prefetched_meanings'
        )
    )

    # 从WordMeaning模型中获取词性映射
    # PART_OF_SPEECH_CHOICES 是一个列表，格式为 [('adj', '形容词'), ('n', '名词'), ...]
    pos_choices = dict(models.WordMeaning.PART_OF_SPEECH_CHOICES)

    # 7. 将单词数据组装为字典
    words_data = []
    for study_list_word_item in queryset:
        # 使用预取的数据，不触发新的数据库查询
        meanings = []
        prefetched_meanings = getattr(study_list_word_item.word, 'prefetched_meanings', [])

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

        words_data.append({
            'word_id': study_list_word_item.word.word_id,
            'spelling': study_list_word_item.word.spelling,
            'phonetic': study_list_word_item.word.phonetic,
            'meaning': study_list_word_item.word.meaning,
            'meanings': meanings,  # 结构化释义列表
            'audio_us': study_list_word_item.word.audio_us,
            'audio_uk': study_list_word_item.word.audio_uk,
            'session_correct': {
                'value': study_list_word_item.session_correct,
                'name': '正确次数',
                'itemStyle': {'color': '#91cc75'}
            } if study_list_word_item.session_correct > 0 else '',
            'session_wrong': {
                'value': study_list_word_item.session_wrong,
                'name': '错误次数',
                'itemStyle': {'color': '#F56C6C'}
            } if study_list_word_item.session_wrong > 0 else '',
            'none': {
                'value': 1,
                'name': '无数据',
                'itemStyle': {'color': '#909399'}
            } if study_list_word_item.session_wrong + study_list_word_item.session_correct <= 0 else '',
            'rate':
                f"{int(study_list_word_item.session_correct / (study_list_word_item.session_wrong + study_list_word_item.session_correct) * 100)}%"
                if study_list_word_item.session_wrong + study_list_word_item.session_correct > 0 else '无数据',
        })

    # 8. 创建上下文
    context = {
        # 会话信息
        'user_session': {
            'session_id': user_study_session_object.session_id,
            'total_correct': user_study_session_object.total_correct,
            'total_wrong': user_study_session_object.total_wrong,
            'created_at': user_study_session_object.created_at,
            'str':{
                'correct': {
                    'value': user_study_session_object.total_correct,
                    'name': '正确单词次数',
                    'itemStyle': {'color': '#91cc75'}
                } if user_study_session_object.total_correct > 0 else '',
                'wrong': {
                    'value': user_study_session_object.total_wrong,
                    'name': '错误单词数',
                    'itemStyle': {'color': '#F56C6C'}
                } if user_study_session_object.total_wrong > 0 else '',
                'none': {
                    'value': 1,
                    'name': '无数据',
                    'itemStyle': {'color': '#909399'}
                } if user_study_session_object.total_wrong + user_study_session_object.total_correct <= 0 else '',
                'rate':
                    f'{int(user_study_session_object.total_correct / (user_study_session_object.total_correct + user_study_session_object.total_wrong) * 100)}%'
                    if user_study_session_object.total_correct + user_study_session_object.total_wrong >0 else '无数据',
            }
        },

        # 会话单词信息
        'words_data': words_data,

        # 分页
        'page_string': page_object.html(),

        # 搜索数据
        'search_data': search_data,
    }
    return render(request, 'user_session/result.html', context)