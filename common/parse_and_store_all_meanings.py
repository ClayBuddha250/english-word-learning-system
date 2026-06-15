import os
import django

# 初始化 Django 环境
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "ENDjango.settings")
django.setup()

from apps.english import models
from utils import parse_and_store_word_meanings


if __name__ == "__main__":
    # 创建所有释义项
    words = models.Word.objects.filter()

    total = words.count()
    success = 0
    fail = 0
    fail_details = []  # 记录失败详情

    print(f"开始创建 {total} 个单词的释义项...")
    for idx, word in enumerate(words, 1):
        print(f"\n[{idx}/{total}] 处理单词：{word.spelling}")
        result = parse_and_store_word_meanings(word)
        # 严格判断是否成功（必须是 True）
        if result is True:
            success += 1
            print(f"  ✅ 创建成功")
        else:
            fail += 1
            fail_details.append(f"{word.spelling}: {result}")
            print(f"  ❌ 失败：{result}")

    print(f"\n创建完成！成功：{success}，失败：{fail}")
    # 打印失败详情（方便排查）
    if fail_details:
        print("\n失败详情：")
        for detail in fail_details:
            print(f"  - {detail}")