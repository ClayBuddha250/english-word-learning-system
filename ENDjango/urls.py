"""
URL configuration for ENDjango project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.urls import path, re_path
from django.views.static import serve

from ENDjango import settings
from apps.english.views import error, account, word_list, word_study, user_session, word_practice

urlpatterns = [
    # 提供媒体文件访问的URL配置
    # 匹配以media/开头的URL，例如：http://example.com/media/myfile.jpg
    # 将URL中media/后面的路径部分作为path参数传递给serve视图
    # 通过document_root参数指定媒体文件的实际存储位置为settings.MEDIA_ROOT
    re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}, name='media'),

    # 错误页面
    path('404/', error.index_404),

    # 账户管理
    path('login/', account.login),
    path('logout/', account.logout),
    path('user_info/', account.user_info),
    path('deactivate/', account.deactivate),

    # 单词管理
    path('wordList/list/', word_list.word_list),
    path('wordList/add/', word_list.word_add),
    path('wordList/adds/', word_list.word_adds),
    path('wordList/delete/', word_list.word_delete),
    path('wordList/get/', word_list.word_get),
    path('wordList/edit/', word_list.word_edit),

    # 会话管理
    path('userSession/list/', user_session.session_list),
    path('userSession/delete/', user_session.session_delete),
    path('userSession/result/', user_session.result),

    # 单词练习
    path('wordPractice/select/', word_practice.select),
    path('wordPractice/practice/', word_practice.practice),
    path('wordPractice/practice/getNextWord/', word_practice.get_next_word),
    path('wordPractice/practice/getCurrentWord/', word_practice.get_current_word),
    path('wordPractice/practice/updateStats/', word_practice.update_stats),
    path('wordPractice/practice/endTest/', word_practice.end_test),

    # 单词背诵
    path('wordStudy/select/', word_study.select),
    path('wordStudy/study/', word_study.study_index),
    path('wordStudy/study/getNextWord/', word_study.get_next_word),
    path('wordStudy/study/getCurrentWord/', word_study.get_current_word),
    path('wordStudy/study/getAnswer/', word_study.get_answer),
    path('wordStudy/study/markAs/', word_study.mark_as),
    path('wordStudy/study/updateStats/', word_study.update_stats),
    path('wordStudy/study/endTest/', word_study.end_test),
]
