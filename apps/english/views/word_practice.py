from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.views.decorators.csrf import csrf_exempt

from apps.english import models
from apps.english.utils.form import PracticeForm


def select(request):
    """ 单词练习选项页面 """
    # 初次进入页面则显示表单来填写
    if request.method == "GET":
        form = PracticeForm()
        return render(request, 'word_practice/select.html', {'form': form})

    # 检测表单输入是否有效
    form = PracticeForm(request.POST)
    if not form.is_valid():
        # 无效则返回错误信息
        return render(request, 'word_practice/select.html', {'form': form})

    # 检测表单输入值是否在允许范围内
    start_index = form.cleaned_data['start_index']
    range_length = form.cleaned_data['range_length']
    word_count = models.Word.objects.all().count()
    if start_index >= word_count:
        form.add_error('start_index', '单词起始值超出单词总数')
        return render(request, 'word_practice/select.html', {'form': form})
    if start_index + range_length >= word_count:
        form.add_error('range_length', '选择范围超出单词总范围')
        return render(request, 'word_practice/select.html', {'form': form})

    # 检测通过则写入session,以便特殊标记用户给用户出题
    # 设置练习配置
    request.session['practice_settings'] = {
        # 单词选择方式
        'word_selection': form.cleaned_data['word_selection'],
        # 抽取单词起始位
        'start_index': start_index,
        # 单词抽取范围
        'range_length': range_length,
    }
    # 设置练习实时进度
    request.session['practice_progress'] = {
        # 应抽取的单词id
        'all_word_ids': [],
        # 已抽取的单词id
        'extracted_words': [],
        # 已抽取单词数量
        'studied_count': 0,
        # 当前练习单词id
        'current_word_id': -1,
    }
    request.session.save()

    # 跳转至练习页面
    return redirect("/wordPractice/practice/")


def practice(request):
    """ 练习页面 """
    # 1. 检查用户session中是否有所需设置
    if 'practice_settings' not in request.session:
        return redirect("/wordPractice/select/")

    return render(request, 'word_practice/practice.html')


@csrf_exempt
def get_next_word(request):
    """ 获取下一个单词 """
    # 1. 检查用户session中是否有所需设置
    if 'practice_settings' not in request.session or 'practice_progress' not in request.session:
        return JsonResponse({
            'status': False,
            'error': '学习设置未配置'
        })
    practice_settings = request.session['practice_settings']
    practice_progress = request.session['practice_progress']
    for setting in ['word_selection', 'start_index', 'range_length']:
        if setting not in practice_settings:
            return JsonResponse({
                'status': False,
                'error': '缺少学习设置配置',
                'end': False
            })
    for setting in ['all_word_ids', 'extracted_words', 'studied_count', 'current_word_id']:
        if setting not in practice_progress:
            return JsonResponse({
                'status': False,
                'error': '缺少学习设置配置',
                'end': False
            })

    # 2. 获取配置并更新部分值
    word_selection = practice_settings['word_selection']
    start_index = practice_settings['start_index']
    range_length = practice_settings['range_length']
    all_word_ids = practice_progress['all_word_ids']
    extracted_words = practice_progress['extracted_words']
    studied_count = practice_progress['studied_count']
    # 判断all_word_ids是否已经保存了可抽取的单词的id
    if len(all_word_ids) <= 0:
        # 若内部无数据则赋予数据(-1是因为下标从0开始,前端是从1开始)
        words = models.Word.objects.order_by('word_id')[start_index - 1:start_index + range_length - 1]
        words_id = []
        for word in words:
            # 添加id记录到列表
            words_id.append(word.word_id)
        practice_progress['all_word_ids'] = words_id
        request.session['practice_progress'] = practice_progress
        request.session.save()
    all_word_ids = practice_progress['all_word_ids']

    # 3. 根据配置抽取单词并记录抽取的单词
    # 检查抽取规则是否为一轮抽取
    if word_selection == "once":
        # 检查是否所有单词都已被抽取
        if len(extracted_words) >= len(all_word_ids):
            return JsonResponse({
                'status': False,
                'error': '一轮抽取时，所有单词都已被抽取',
                'end': True if word_selection == 'once' and practice_progress['studied_count'] >= len(
                    all_word_ids) else False,
            })

        # 从所有单词中移除已抽取的单词
        available_word_ids = [wid for wid in all_word_ids if wid not in extracted_words]

        if not available_word_ids:
            return JsonResponse({
                'status': False,
                'error': '无可用单词',
                'end': False
            })

        # 从可用单词中顺序抽取
        get_word_id = available_word_ids[0]
    else:
        # 如果不是once模式，允许重复抽取
        if studied_count >= len(all_word_ids):
            studied_count = 0
        get_word_id = all_word_ids[studied_count]
    # 获取单词对象
    word_object = models.Word.objects.get(word_id=get_word_id)
    extracted_words.append(get_word_id)
    practice_progress['extracted_words'] = extracted_words
    request.session['practice_progress'] = practice_progress
    practice_progress['current_word_id'] = get_word_id
    # 增加单词计数
    practice_progress['studied_count'] = studied_count + 1
    request.session['practice_settings'] = practice_settings
    request.session['practice_progress'] = practice_progress
    request.session.save()

    # 4. 获取单词音频,优先使用美音,都没有则设置为None
    audio_us_str = str(word_object.audio_us) if word_object.audio_us is not None else ""
    audio_uk_str = str(word_object.audio_uk) if word_object.audio_uk is not None else ""
    has_us_audio = bool(audio_us_str.strip())
    has_uk_audio = bool(audio_uk_str.strip())
    audio = None
    if has_us_audio:
        audio = word_object.audio_us.url
    elif has_uk_audio:
        audio = word_object.audio_uk.url

    # 5. 根据配置创建上下文
    context = {
        'word_id': word_object.word_id,
        'spelling': word_object.spelling,
        'phonetic': word_object.phonetic,
        'meaning': word_object.meaning,
        'audio': audio,
    }

    # 6. 上传数据到前端
    return JsonResponse({
        'status': True,
        'word_data': context,
    })


@csrf_exempt
def get_current_word(request):
    """ 获取当前单词 """
    # 1. 检查用户session中是否有所需设置
    if 'practice_progress' not in request.session:
        return JsonResponse({
            'status': False,
            'error': '学习设置未配置'
        })
    practice_progress = request.session['practice_progress']
    if 'current_word_id' not in practice_progress:
        return JsonResponse({
            'status': False,
            'error': '缺少学习设置配置'
        })

    # 2. 获取配置并更新部分值
    current_word_id = practice_progress['current_word_id']
    if current_word_id == -1:
        return JsonResponse({
            'status': False,
            'error': '页面未更新,id不存在'
        })

    # 3. 根据配置获取单词
    word_object = models.Word.objects.get(word_id=current_word_id)
    if word_object is None:
        return JsonResponse({
            'status': False,
            'error': '单词不存在'
        })

    # 4. 获取单词音频,优先使用美音,都没有则设置为None
    audio_us_str = str(word_object.audio_us) if word_object.audio_us is not None else ""
    audio_uk_str = str(word_object.audio_uk) if word_object.audio_uk is not None else ""
    has_us_audio = bool(audio_us_str.strip())
    has_uk_audio = bool(audio_uk_str.strip())
    audio = None
    if has_us_audio:
        audio = word_object.audio_us.url
    elif has_uk_audio:
        audio = word_object.audio_uk.url

    # 5. 根据配置创建上下文
    context = {
        'word_id': word_object.word_id,
        'spelling': word_object.spelling,
        'phonetic': word_object.phonetic,
        'meaning': word_object.meaning,
        'audio': audio,
    }

    # 6. 上传数据到前端
    return JsonResponse({
        'status': True,
        'word_data': context,
    })


@csrf_exempt
def update_stats(request):
    """ 更新数据 """
    # 1. 检查用户session中是否有所需设置
    if 'practice_progress' not in request.session:
        return JsonResponse({
            'status': False,
            'error': '学习设置未配置'
        })
    practice_progress = request.session['practice_progress']
    for setting in ['all_word_ids', 'studied_count']:
        if setting not in practice_progress:
            return JsonResponse({
                'status': False,
                'error': '缺少学习设置配置'
            })

    # 2. 获取配置并修改
    all_word_ids = practice_progress['all_word_ids']
    studied_count = practice_progress['studied_count']

    # 3. 创建上下文
    context = {
        'all_count': len(all_word_ids),
        'studied_count': studied_count,
    }

    return JsonResponse({
        'status': True,
        'data': context,
    })


@csrf_exempt
def end_test(request):
    """ 结束测试 """
    # 1. 检查用户session中是否有所需设置
    if 'practice_settings' not in request.session or 'practice_progress' not in request.session:
        return JsonResponse({
            'status': False,
            'error': '学习设置未配置'
        })

    # 2. 清理用户的session
    del request.session['practice_settings']
    del request.session['practice_progress']

    # 3. 返回成功响应
    return JsonResponse({
        'status': True,
    })
