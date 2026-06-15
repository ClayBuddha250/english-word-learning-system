import re
from typing import Union, Optional

import inflect
import requests
from django.core.files.base import ContentFile
from django.db import transaction

from apps.english import models


def clean_word(word: str) -> str:
    """清理单词：去掉换行、空格、特殊符号，统一转小写"""
    if not word:
        return ""
    # 转小写 + 去除换行/空格/制表符
    word = word.lower().strip().replace("\n", "").replace("\r", "").replace(" ", "")
    # 移除多余的标点（保留连字符，比如 ice-cream）
    word = re.sub(r'[^\w\-]', '', word)
    return word


def download_word_audio(word_obj: models.Word) -> Union[bool, str]:
    """
    自动从有道词典下载单词的美/英发音音频，保存到模型字段
    :param word_obj: Word 模型实例
    :return: 成功返回 True（bool），失败返回错误描述（str）
    """
    original_spelling = word_obj.spelling
    word = clean_word(original_spelling)

    # 空单词直接跳过
    if not word:
        return f"单词 {original_spelling}：清理后为空，跳过下载"

    # 1. 将 FileField 转为字符串，处理 null 情况
    audio_us_str = str(word_obj.audio_us) if word_obj.audio_us is not None else ""
    audio_uk_str = str(word_obj.audio_uk) if word_obj.audio_uk is not None else ""

    # 2. 去除首尾空格，判断是否为有效路径（非空）
    has_us_audio = bool(audio_us_str.strip())
    has_uk_audio = bool(audio_uk_str.strip())

    # 3. 只要有一个音频有效，就跳过
    if has_us_audio or has_uk_audio:
        print("跳过单词")
        return True

    # 有道词典发音接口（核心替换点）
    us_audio_url = f"https://dict.youdao.com/dictvoice?audio={word}&type=1"  # 美音
    uk_audio_url = f"https://dict.youdao.com/dictvoice?audio={word}&type=2"  # 英音

    has_download = False
    try:
        # 1. 下载美式发音
        try:
            us_response = requests.get(us_audio_url, timeout=10)
            us_response.raise_for_status()  # 抛出HTTP错误
            # 验证音频内容（排除空文件）
            if len(us_response.content) > 100:
                # 保存美音文件（自定义文件名，避免覆盖）
                word_obj.audio_us.save(
                    f"{word}_us.mp3",
                    ContentFile(us_response.content),
                    save=False  # 暂不保存到数据库
                )
                has_download = True
        except Exception as e:
            # 美音下载失败不终止，继续尝试英音
            pass

        # 2. 下载英式发音
        try:
            uk_response = requests.get(uk_audio_url, timeout=10)
            uk_response.raise_for_status()
            if len(uk_response.content) > 100:
                # 保存英音文件
                word_obj.audio_uk.save(
                    f"{word}_uk.mp3",
                    ContentFile(uk_response.content),
                    save=False
                )
                has_download = True
        except Exception as e:
            # 英音下载失败不终止
            pass

        # 3. 统一保存到数据库
        if has_download:
            word_obj.save()  # 只有下载到音频才保存，避免空操作
            return True
        else:
            return f"单词 {original_spelling}：有道接口未获取到有效音频（美音/英音均失败）"

    except Exception as e:
        return f"单词 {original_spelling} 处理异常：{str(e)}"


def parse_and_store_word_meanings(word_object: models.Word) -> Union[bool, str]:
    """
    将单个Word模型中的meaning字段解析并存储到WordMeaning模型中

    Args:
        word_object: Word模型实例

    Returns:
        bool: 成功返回True
        str: 失败返回错误信息
    """
    # 检查是否有释义
    if not word_object.meaning or not word_object.meaning.strip():
        return f"单词 {word_object.spelling} 没有释义内容"

    # 正则表达式模式：匹配词性缩写和释义
    # 匹配格式如: "adj.可塑料的 可塑的 体态好的" 或 "vt.出席 照顾"
    pattern = r'([a-z]+\.)\s*([^.]+?)(?=\s*[a-z]+\.|$)'

    # 解析每个词性及其释义
    meaning_text = word_object.meaning.strip()
    matches = list(re.finditer(pattern, meaning_text))

    if not matches:
        # 如果正则匹配失败，尝试简单分割
        return f"无法解析单词 {word_object.spelling} 的释义格式: {meaning_text}"

    # 获取有效的词性列表
    pos_abbrev_to_full = models.WordMeaning.POS_ABBREV_TO_FULL
    valid_pos_abbrs = set(pos_abbrev_to_full.keys())

    # 创建可添加释义列表,若中间出现未定义词性则不添加任何释义
    store_meaning_list = []
    for match in matches:
        pos_abbr = match.group(1).lower().replace('.', '')  # 去掉点号
        definitions = match.group(2).strip()

        # 如果词性不在预定义列表中,不记录此单词释义
        if pos_abbr not in valid_pos_abbrs:
            return f"单词 {word_object.spelling} 释义词性不存在: ({pos_abbr} -> {definitions})"

        # 修复2：正确获取缩写对应的完整名称
        full_pos = pos_abbrev_to_full[pos_abbr]
        store_meaning_list.append((full_pos, definitions))

    # 如果没有任何有效释义，返回失败
    if not store_meaning_list:
        return f"单词 {word_object.spelling} 没有有效的释义"

    try:
        with transaction.atomic():
            # 删除该单词已存在的释义记录
            models.WordMeaning.objects.filter(word=word_object).delete()

            # 一次性创建所有释义
            for pos_abbr, definitions in store_meaning_list:
                models.WordMeaning.objects.create(
                    word=word_object,
                    pos_type=pos_abbr,
                    definition=definitions
                )

            return True

    except Exception as e:
        return f"存储单词 {word_object.spelling} 释义时出错: {str(e)}"


def get_word_by_pos(word: str, pos_type: str) -> Optional[str]:
    """
    将单词原型转换为对应词性的单词并返回（基于 inflect 库实现）

    Args:
        word: 要转换的单词原型拼写（纯英文，小写/大写均可）
        pos_type: 要转换成的词性

    Returns:
        str: 成功时,返回转换后的单词拼写（小写统一格式）
        None: 失败时,返回空
    """
    # 获取词性选择集合（从你的模型中读取）
    part_of_speech_choices = tuple( a for a,b in models.WordMeaning.PART_OF_SPEECH_CHOICES )

    # 前置处理：统一小写 + 去空格，空单词直接返回None
    word_clean = word.strip().lower()
    if not word_clean:
        return None

    # 初始化inflect引擎
    p = inflect.engine()

    # 构建词性别名映射（兼容简写/同义词性）
    pos_alias_map = {
        'conj': 'conjunction',  # conj 映射到 conjunction
        'transitive verb': 'verb',  # 及物动词归为动词变形
        'intransitive verb': 'verb',  # 不及物动词归为动词变形
        'auxiliary verb': 'verb',  # 助动词归为动词变形
    }

    # 处理词性别名（比如 conj → conjunction，及物动词→verb）
    pos_target = pos_alias_map.get(pos_type.lower(), pos_type.lower())

    try:
        # 根据目标词性进行相应的转换
        if pos_target == 'noun':
            # 名词：转换为复数形式
            plural_form = p.plural(word_clean)
            return plural_form.lower()

        elif pos_target == 'verb':
            # 动词：转换为现在分词/动名词形式
            # inflect的present_participle方法返回现在分词/动名词
            present_part = p.present_participle(word_clean)
            return present_part.lower()

        elif pos_target == 'adjective':
            # 形容词：尝试比较级/最高级
            # 注意：inflect不直接支持形容词比较级，这里返回原形
            # 如果需要比较级/最高级，可以使用其他库如pattern或textblob
            return word_clean

        elif pos_target == 'adverb':
            # 副词：通常保持不变
            return word_clean

        elif pos_target == 'pronoun':
            # 代词：处理主格、宾格等
            # inflect不直接处理代词，这里简单处理常见代词
            pronoun_map = {
                'i': 'me',
                'me': 'i',
                'he': 'him',
                'him': 'he',
                'she': 'her',
                'her': 'she',
                'it': 'it',
                'we': 'us',
                'us': 'we',
                'they': 'them',
                'them': 'they',
                'my': 'mine',
                'mine': 'my',
                'your': 'yours',
                'yours': 'your',
                'his': 'his',
                'her': 'hers',
                'hers': 'her',
                'its': 'its',
                'our': 'ours',
                'ours': 'our',
                'their': 'theirs',
                'theirs': 'their',
            }
            return pronoun_map.get(word_clean, word_clean)

        elif pos_target == 'numeral':
            # 数词：处理数字转单词或序数词
            # inflect支持将数字转换为单词和序数词
            try:
                # 尝试将输入解析为数字
                num = int(word_clean)
                # 转换为序数词（如1st, 2nd等）
                ordinal = p.ordinal(num)
                return ordinal.lower()
            except ValueError:
                # 如果不是数字，返回原形
                return word_clean

        elif pos_target in ['preposition', 'conjunction', 'interjection',
                            'article', 'abbreviation', 'prefix']:
            # 这些词性通常没有形态变化
            return word_clean

        else:
            # 未识别的词性，返回原形
            return word_clean

    except Exception as e:
        # 异常处理：返回None
        print(f"Error processing word '{word}' with pos '{pos_type}': {e}")
        return None