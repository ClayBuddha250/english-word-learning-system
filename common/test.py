import os
import django

# 初始化 Django 环境
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "ENDjango.settings")
django.setup()

from utils import get_word_by_pos

if __name__ == "__main__":
    print(get_word_by_pos("happy", "adjective"))  # happier
    print(get_word_by_pos("child", "noun"))       # children
    print(get_word_by_pos("eat", "verb"))         # ate
    print(get_word_by_pos("quick", "adverb"))     # quickly
    print(get_word_by_pos("in", "preposition"))   # in