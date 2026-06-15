import random

from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.views.decorators.csrf import csrf_exempt

from apps.english.utils.form import ReciteForm
from apps.english import models


def select(request):
    """ 选择背诵方式 """
    # 初次进入页面则显示表单来填写
    if request.method == "GET":
        form = ReciteForm()
        return render(request, 'word_study/select.html', {'form': form})

    # 检测表单输入是否有效
    form = ReciteForm(request.POST)
    if not form.is_valid():
        # 无效则返回错误信息
        return render(request, 'word_study/select.html', {'form': form})

    # 检测表单输入值是否在允许范围内
    start_index = form.cleaned_data['start_index']
    range_length = form.cleaned_data['range_length']
    word_count = models.Word.objects.all().count()
    if start_index >= word_count:
        form.add_error('start_index', '单词起始值超出单词总数')
        return render(request, 'word_study/select.html', {'form': form})
    if start_index + range_length >= word_count:
        form.add_error('range_length', '选择范围超出单词总范围')
        return render(request, 'word_study/select.html', {'form': form})

    # 检测通过则写入session,以便特殊标记用户给用户出题
    # 设置学习配置
    request.session['study_settings'] = {
        # 单词背诵方式
        'recite_method': form.cleaned_data['recite_method'],
        # 单词选择方式
        'word_selection': form.cleaned_data['word_selection'],
        # 抽取单词起始位
        'start_index': start_index,
        # 单词抽取范围
        'range_length': range_length,
        # 是否已经初始化
        'init': False,
    }
    # 设置学习实时进度
    request.session['study_progress'] = {
        # 应抽取的单词id
        'all_word_ids': [],
        # 已抽取的单词id
        'extracted_words': [],
        # 已背诵单词属性记录
        'studied_words': {},
        # 已抽取单词数量
        'studied_count': 0,
        # 正确的单词数量
        'session_correct': 0,
        # 当前单词背诵方式
        'recite_method': 'spell',
        # 当前背诵单词id
        'current_word_id': -1,
    }
    request.session.save()

    # 跳转至练习页面
    return redirect("/wordStudy/study/")


def study_index(request):
    """ 练习页面 """
    # 1. 检查用户session中是否有所需设置
    if 'study_settings' not in request.session:
        return redirect("/wordStudy/select/")
    study_settings = request.session['study_settings']
    if 'init' not in study_settings:
        return redirect("/wordStudy/select/")

    # 2. 配置
    request.session['study_settings']['init'] = False
    request.session.save()

    return render(request, 'word_study/study.html')


@csrf_exempt
def get_next_word(request):
    """ 获取下一份单词 """
    # 1. 检查用户session中是否有所需设置
    if 'study_settings' not in request.session or 'study_progress' not in request.session:
        return JsonResponse({
            'status': False,
            'error': '学习设置未配置'
        })
    study_settings = request.session['study_settings']
    study_progress = request.session['study_progress']
    for setting in ['recite_method', 'word_selection', 'start_index', 'range_length']:
        if setting not in study_settings:
            return JsonResponse({
                'status': False,
                'error': '缺少学习设置配置'
            })
    for setting in ['all_word_ids', 'extracted_words', 'recite_method', 'studied_words', 'studied_count',
                    'current_word_id']:
        if setting not in study_progress:
            return JsonResponse({
                'status': False,
                'error': '缺少学习设置配置'
            })

    # 2. 获取配置并更新部分值
    recite_method = study_settings['recite_method']
    word_selection = study_settings['word_selection']
    start_index = study_settings['start_index']
    range_length = study_settings['range_length']
    all_word_ids = study_progress['all_word_ids']
    extracted_words = study_progress['extracted_words']
    studied_words = study_progress['studied_words']
    # 判断all_word_ids是否已经保存了可抽取的单词的id
    if len(all_word_ids) <= 0:
        # 若内部无数据则赋予数据(-1是因为下标从0开始,前端是从1开始)
        words = models.Word.objects.order_by('word_id')[start_index - 1:start_index + range_length - 1]
        words_id = []
        for word in words:
            # 添加id记录到列表
            words_id.append(word.word_id)

            # 创建每个单词的正确错误记录
            studied_words[word.word_id] = {"correct_count": 0, "wrong_count": 0}
        study_progress['all_word_ids'] = words_id
        study_progress['studied_words'] = studied_words
        request.session['study_progress'] = study_progress
        request.session.save()
    all_word_ids = study_progress['all_word_ids']

    # 3. 根据配置抽取单词并记录抽取的单词
    # 检查抽取规则是否为一轮抽取
    if word_selection == "once":
        # 检查是否所有单词都已被抽取
        if len(extracted_words) >= len(all_word_ids):
            return JsonResponse({
                'status': False,
                'error': '一轮抽取时，所有单词都已被抽取',
                'end': True if word_selection == 'once' and study_progress['studied_count'] >= len(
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

        # 从可用单词中随机抽取
        get_word_id = random.choice(available_word_ids)
    else:
        # 如果不是once模式，允许重复抽取
        get_word_id = all_word_ids[random.randint(0, len(all_word_ids) - 1)]
    # 获取单词对象
    word_object = models.Word.objects.get(word_id=get_word_id)
    extracted_words.append(get_word_id)
    study_progress['extracted_words'] = extracted_words
    study_progress['current_word_id'] = get_word_id
    request.session['study_progress'] = study_progress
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
    if recite_method == 'random':
        recite_method = 'spell' if random.randint(0, 1) == 0 else 'meaning'
    study_progress['recite_method'] = recite_method
    study_settings['init'] = True
    request.session['study_settings'] = study_settings
    request.session.save()
    context = {
        'word_id': word_object.word_id,
        'topic': word_object.spelling if recite_method == 'spell' else word_object.meaning,
        'phonetic': word_object.phonetic,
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
    if 'study_settings' not in request.session or 'study_progress' not in request.session:
        return JsonResponse({
            'status': False,
            'error': '学习设置未配置',
            'end': False
        })
    study_settings = request.session['study_settings']
    study_progress = request.session['study_progress']
    if 'init' not in study_settings:
        return JsonResponse({
            'status': False,
            'error': '缺少学习设置配置',
            'end': False
        })
    if 'current_word_id' not in study_progress or 'recite_method' not in study_progress:
        return JsonResponse({
            'status': False,
            'error': '缺少学习设置配置',
            'end': False
        })

    # 2. 获取配置并更新部分值
    recite_method = study_progress['recite_method']
    current_word_id = study_progress['current_word_id']

    # 3. 根据配置获取单词
    word_object = models.Word.objects.get(word_id=current_word_id)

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
    study_settings['init'] = True
    request.session['study_settings'] = study_settings
    request.session.save()
    context = {
        'word_id': word_object.word_id,
        'topic': word_object.spelling if recite_method == 'spell' else word_object.meaning,
        'phonetic': word_object.phonetic,
        'audio': audio,
    }

    # 6. 上传数据到前端
    return JsonResponse({
        'status': True,
        'word_data': context,
    })


@csrf_exempt
def get_answer(request):
    """ 获取单词答案 """
    # 1. 检查用户session中是否有所需设置
    if 'study_progress' not in request.session:
        return JsonResponse({
            'status': False,
            'error': '学习设置未配置'
        })
    study_progress = request.session['study_progress']
    if 'recite_method' not in study_progress:
        return JsonResponse({
            'status': False,
            'error': '缺少学习设置配置'
        })

    # 2. 获取所有所需配置
    recite_method = study_progress['recite_method']

    # 3. 获取单词
    word_id = request.POST.get('word_id', None)
    if word_id is None or word_id == '-1':
        # 获取失败返回错误
        return JsonResponse({
            'status': False,
            'error': '未获取到id'
        })
    word_object = models.Word.objects.filter(word_id=word_id).first()

    # 4.系统判断
    input_answer = request.POST.get('input', None)
    if input_answer is None:
        return JsonResponse({
            'status': False,
            'error': '没有答案输入'
        })
    # 判断是否为拼写判断
    sys_check = ""
    if recite_method == 'meaning':
        # 判断输入拼写与单词拼写一致
        if word_object.spelling == input_answer:
            sys_check = "正确"
        else:
            sys_check = "错误"
    else:
        sys_check = "自行判断"

    return JsonResponse({
        'status': True,
        'answer': word_object.spelling if recite_method == 'meaning' else word_object.meaning,
        'sys_check': sys_check,
    })


@csrf_exempt
def mark_as(request):
    """ 记录单词的正确与否 """
    # 1. 检查用户session中是否有所需设置
    if 'study_progress' not in request.session:
        return JsonResponse({
            'status': False,
            'error': '学习设置未配置'
        })
    study_progress = request.session['study_progress']
    for setting in ['studied_words', 'studied_count', 'session_correct']:
        if setting not in study_progress:
            return JsonResponse({
                'status': False,
                'error': '缺少学习设置配置'
            })

    # 2. 获取所有所需配置
    studied_words = study_progress['studied_words']

    # 3. 计算并更新属性
    mark_word_id = request.POST.get('word_id', None)
    if mark_word_id is None or mark_word_id == '-1':
        return JsonResponse({
            'status': False,
            'error': '当前记录的单词不存在'
        })
    if mark_word_id not in studied_words:
        return JsonResponse({
            'status': False,
            'error': '当前记录的单词不在练习的范围内'
        })
    mark_as_ = request.POST.get('as', None)
    if mark_as_ is None:
        return JsonResponse({
            'status': False,
            'error': '缺少单词正确或错误的信息'
        })
    if mark_as_ == 'right':
        studied_words[mark_word_id]["correct_count"] += 1
        study_progress['session_correct'] += 1
    elif mark_as_ == 'wrong':
        studied_words[mark_word_id]["wrong_count"] += 1
    study_progress['studied_count'] += 1
    request.session['study_progress'] = study_progress
    request.session.save()

    # 5. 返回成功信息
    return JsonResponse({
        'status': True,
    })


@csrf_exempt
def update_stats(request):
    """ 更新数据 """
    # 1. 检查用户session中是否有所需设置
    if 'study_progress' not in request.session:
        return JsonResponse({
            'status': False,
            'error': '学习设置未配置'
        })
    study_progress = request.session['study_progress']
    for setting in ['all_word_ids', 'studied_count', 'session_correct']:
        if setting not in study_progress:
            return JsonResponse({
                'status': False,
                'error': '缺少学习设置配置'
            })

    # 2. 获取配置并修改
    all_word_ids = study_progress['all_word_ids']
    studied_count = study_progress['studied_count']
    session_correct = study_progress['session_correct']

    # 3. 创建上下文
    context = {
        'all_count': len(all_word_ids),
        'studied_count': studied_count,
        'rate': int(session_correct / studied_count * 100) if studied_count != 0 else 100,
    }

    return JsonResponse({
        'status': True,
        'data': context,
    })


@csrf_exempt
def end_test(request):
    """ 结束测试 """
    # 1. 检查用户session中是否有所需设置
    if 'study_settings' not in request.session or 'study_progress' not in request.session:
        return JsonResponse({
            'status': False,
            'error': '学习设置未配置'
        })
    study_progress = request.session['study_progress']
    for setting in ['studied_words', 'studied_count', 'session_correct']:
        if setting not in study_progress:
            return JsonResponse({
                'status': False,
                'error': '缺少学习设置配置'
            })

    # 2. 获取配置
    studied_words = study_progress['studied_words']
    studied_count = study_progress['studied_count']
    session_correct = study_progress['session_correct']

    # 3. 获取用户
    user_id = request.session['info']['id']

    try:
        # 使用事务包装所有数据库操作
        with transaction.atomic():
            # 3.1 获取用户
            try:
                user_object = models.User.objects.get(user_id=user_id)
            except models.User.DoesNotExist:
                return JsonResponse({
                    'status': False,
                    'error': '查询用户时用户不存在'
                })

            # 4. 创建会话数据
            # created_at字段是auto_now_add=True，会自动设置，不需要手动传入
            user_study_session_object = models.UserStudySession.objects.create(
                user=user_object,
                total_correct=session_correct,
                total_wrong=studied_count - session_correct,
            )

            # 5. 创建 背诵单单词项模型 与 用户单词学习记录模型
            for word_id, word_data in studied_words.items():
                # 5.1 获取单词
                try:
                    word_object = models.Word.objects.get(word_id=word_id)
                except models.Word.DoesNotExist:
                    # 回滚事务，不保存任何数据
                    raise ValueError(f'在查询单词时单词不存在: {word_id}')

                # 5.2 创建背诵单单词项模型
                models.StudyListWordItem.objects.create(
                    study_list=user_study_session_object,
                    word=word_object,
                    session_correct=word_data['correct_count'],
                    session_wrong=word_data['wrong_count'],
                )

                # 5.3 检查用户单词学习记录模型是否存在
                try:
                    # 使用get获取现有记录
                    user_word_study_record_object = models.UserWordStudyRecord.objects.get(
                        user=user_object,
                        word=word_object
                    )
                    # 若模型已存在则更新模型
                    user_word_study_record_object.correct_count += word_data['correct_count']
                    user_word_study_record_object.wrong_count += word_data['wrong_count']
                    user_word_study_record_object.save()

                except models.UserWordStudyRecord.DoesNotExist:
                    # 若模型不存在则创建模型
                    models.UserWordStudyRecord.objects.create(
                        user=user_object,
                        word=word_object,
                        correct_count=word_data['correct_count'],
                        wrong_count=word_data['wrong_count'],
                    )

            # 6. 清理用户的session
            del request.session['study_settings']
            del request.session['study_progress']

            # 7. 返回成功响应
            return JsonResponse({
                'status': True,
                'user_study_session': str(user_study_session_object.session_id),
            })

    except ValueError as e:
        # 处理业务逻辑错误
        return JsonResponse({
            'status': False,
            'error': str(e)
        })

    except Exception as e:
        # 处理其他所有异常
        # 注意：由于使用了transaction.atomic()，发生异常时会自动回滚
        return JsonResponse({
            'status': False,
            'error': f'保存学习记录时发生错误，已回滚所有操作:{e}',
        })
