import uuid

from django.db import models


class Word(models.Model):
    """
    单词模型
    存储单词的拼写、读音、意义、音频路径

    Attributes:
        word_id: 单词唯一标识，主键
        spelling: 单词拼写，用于索引和搜索
        phonetic: 单词音标，记录发音
        meaning: 单词释义，存储主要含义
        audio_us: 美式发音音频路径,默认为null,不存在音频则为"",存在则为音频路径
        audio_uk: 英式发音音频路径,默认为null,不存在音频则为"",存在则为音频路径
    """
    word_id = models.AutoField(
        primary_key=True,
        verbose_name="单词ID",
        help_text="单词唯一标识，自增主键",
        db_comment="单词唯一标识，用于关联单词相关记录"
    )

    spelling = models.CharField(
        max_length=100,
        verbose_name="单词拼写",
        help_text="请输入单词的英文字母拼写，如：apple",
        db_index=True,  # 添加索引提高查询效率
        db_comment="单词英文拼写，建立唯一索引"
    )

    phonetic = models.CharField(
        max_length=100,
        verbose_name="音标",
        help_text="请输入单词的国际音标，如：/ˈæpəl/",
        blank=True,  # 允许为空
        null=True,
        db_comment="单词国际音标，用于发音指导"
    )

    meaning = models.TextField(
        verbose_name="单词释义",
        help_text="请输入单词的主要中文释义,各释义以';'间隔",
        db_comment="单词的主要中文含义，支持长文本"
    )

    audio_us = models.FileField(
        upload_to="pronunciation/us/",  # 音频文件存储路径（media/pronunciation/us/）
        verbose_name="美式发音音频",
        help_text="上传单词的美式发音MP3文件，或留空自动下载",
        blank=True,  # 允许为空（未上传/未下载时）
        null=True,
        db_comment="美式发音音频文件路径，关联media目录下的MP3文件"
    )

    audio_uk = models.FileField(
        upload_to="pronunciation/uk/",  # 音频文件存储路径（media/pronunciation/uk/）
        verbose_name="英式发音音频",
        help_text="上传单词的英式发音MP3文件，或留空自动下载",
        blank=True,  # 允许为空
        null=True,
        db_comment="英式发音音频文件路径，关联media目录下的MP3文件"
    )


class WordMeaning(models.Model):
    """
    单词意义模型
    存储单词各种形态的意义

    Attributes:
        meaning_id: 释义id,唯一标识一条释义
        word: 关联单词,标识此释义属于哪个单词
        pos_type: 释义类型,标识此意义属于单词的什么形态(如adj, n等)
        definition: 类型对应释义
    """
    # 缩写转完整名称的字典（核心映射）
    POS_ABBREV_TO_FULL = {
        'adj': 'adjective',
        'a': 'adjective',
        'n': 'noun',
        'pref': 'prefix',
        'v': 'verb',
        'vt': 'transitive verb',
        'vi': 'intransitive verb',
        'adv': 'adverb',
        'prep': 'preposition',
        'conj': 'conjunction',
        'pron': 'pronoun',
        'int': 'interjection',
        'num': 'numeral',
        'art': 'article',
        'abbr': 'abbreviation',
        'v.aux': 'auxiliary verb'
    }

    # 词性选择定义
    PART_OF_SPEECH_CHOICES = [
        ('adjective', '形容词'),
        ('noun', '名词'),
        ('prefix', '前缀'),
        ('verb', '动词'),
        ('transitive verb', '及物动词'),
        ('intransitive verb', '不及物动词'),
        ('adverb', '副词'),
        ('preposition', '介词'),
        ('conjunction', '连词'),
        ('pronoun', '代词'),
        ('interjection', '感叹词'),
        ('numeral', '数词'),
        ('article', '冠词'),
        ('conj', '连词'),
        ('abbreviation', '缩写'),
        ('auxiliary verb', '助动词'),
    ]

    meaning_id = models.AutoField(
        primary_key=True,
        verbose_name="释义ID",
        help_text="释义唯一标识，自增主键",
        db_comment="释义唯一标识，用于标识单词的不同意义"
    )

    word = models.ForeignKey(
        'Word',
        on_delete=models.CASCADE,
        verbose_name="关联单词",
        help_text="选择此释义所属的单词",
        related_name='meanings',
        db_comment="关联到单词表，标识此释义属于哪个单词"
    )

    pos_type = models.CharField(
        max_length=32,
        choices=PART_OF_SPEECH_CHOICES,
        verbose_name="释义类型",
        help_text="选择单词的词性，如名词、动词等",
        db_comment="单词的词性，标识意义的形态"
    )

    definition = models.TextField(
        verbose_name="释义内容",
        help_text="请输入针对此词性的中文释义",
        db_comment="单词对应词性的中文含义"
    )


class User(models.Model):
    """
    用户模型
    存储系统用户的基本信息
    Attributes:
        user_id: ID,用于关联用户记录单词的表
        name: 用户姓名，用于显示和身份标识
        password: 加密后的密码，用于用户认证
        level: 用户等级,用于管理用户修改单词库的权限
        is_logged_in: 是否处于登录状态
        current_session_key: 当前登录的会话标识
    """
    user_id = models.AutoField(
        primary_key=True,
        verbose_name="用户ID",
        help_text="用户唯一标识，自增主键",
        db_comment="用于关联用户记录单词的表"
    )
    name = models.CharField(
        max_length=100,
        verbose_name="姓名",
        help_text="请输入用户名称",
        db_comment="用于显示和身份标识"
    )
    password = models.CharField(
        max_length=100,
        verbose_name="密码",
        help_text="请输入密码",
        db_comment="用于用户认证"
    )
    level_choices = [
        (1, '普通使用者'),
        (2, '管理员'),
    ]
    level = models.SmallIntegerField(
        choices=level_choices,
        verbose_name="用户权限等级",
        help_text="输入权限",
        db_comment="用于管理用户修改数据库的权限",
        default=1,
    )
    is_logged_in = models.BooleanField(
        verbose_name="是否已登录",
        default=False,
        db_comment="标记用户是否处于登录状态，防止多设备登录"
    )
    current_session_key = models.CharField(
        max_length=100,
        verbose_name="当前会话标识",
        null=True,
        blank=True,
        db_comment="记录当前登录设备的会话ID"
    )

    def __str__(self):
        return self.name


class UserWordStudyRecord(models.Model):
    """
    用户单词学习记录模型
    记录用户对每个单词的背诵情况，包括正确和错误的次数

    Attributes:
        user: 关联用户，用于识别此记录属于哪位用户
        word: 关联单词，用于识别记录的是哪个单词
        correct_count: 单词正确背诵次数
        wrong_count: 单词错误背诵次数
    """

    # 关联用户
    user = models.ForeignKey(
        'User',
        on_delete=models.CASCADE,
        verbose_name="用户",
        help_text="关联用户，记录属于哪位用户",
        related_name='word_study_records',  # 反向查询名称
        db_comment="关联用户，记录此学习记录属于哪个用户"
    )

    # 关联单词
    word = models.ForeignKey(
        'Word',
        on_delete=models.CASCADE,
        verbose_name="单词",
        help_text="关联单词，记录用户学习的是哪个单词",
        related_name='user_study_records',  # 反向查询名称
        db_comment="关联单词，记录用户学习的是哪个单词"
    )

    # 正确次数
    correct_count = models.PositiveIntegerField(
        default=0,
        verbose_name="正确次数",
        help_text="单词背诵正确的次数",
        db_comment="用户对该单词背诵正确的次数"
    )

    # 错误次数
    wrong_count = models.PositiveIntegerField(
        default=0,
        verbose_name="错误次数",
        help_text="单词背诵错误的次数",
        db_comment="用户对该单词背诵错误的次数"
    )


class StudyListWordItem(models.Model):
    """
    背诵单单词项模型
    记录背诵单包含的单词及其在此次背诵中的表现

    Attributes:
        study_list: 关联的背诵单
        word: 关联的单词
        session_correct: 本次背诵中该单词正确次数
        session_wrong: 本次背诵中该单词错误次数
    """
    study_list = models.ForeignKey(
        'UserStudySession',
        on_delete=models.CASCADE,
        verbose_name="背诵单",
        related_name='word_items',
        db_comment="关联的背诵单"
    )

    word = models.ForeignKey(
        'Word',
        on_delete=models.CASCADE,
        verbose_name="单词",
        db_comment="背诵单中包含的单词"
    )

    session_correct = models.PositiveIntegerField(
        default=0,
        verbose_name="本次正确次数",
        db_comment="本次背诵中该单词的正确次数"
    )

    session_wrong = models.PositiveIntegerField(
        default=0,
        verbose_name="本次错误次数",
        db_comment="本次背诵中该单词的错误次数"
    )

    class Meta:
        unique_together = ['study_list', 'word']  # 确保单词在同一个背诵单中不重复


class UserStudySession(models.Model):
    """
    用户学习会话模型
    记录用户单次背诵的整体情况

    Attributes:
        session_id: 会话ID，唯一标识一次学习会话
        user: 关联用户
        total_correct: 本次背诵总正确数
        total_wrong: 本次背诵总错误数
        created_at: 背诵时间
    """
    session_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        verbose_name="会话ID",
        db_comment="唯一标识一次学习会话"
    )

    user = models.ForeignKey(
        'User',
        on_delete=models.CASCADE,
        verbose_name="用户",
        related_name='study_sessions',
        db_comment="关联的用户"
    )

    total_correct = models.PositiveIntegerField(
        default=0,
        verbose_name="总正确数",
        db_comment="本次背诵的总正确次数"
    )

    total_wrong = models.PositiveIntegerField(
        default=0,
        verbose_name="总错误数",
        db_comment="本次背诵的总错误次数"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="创建时间",
        db_comment="背诵会话的创建时间"
    )

    def __str__(self):
        return f"{self.user.name}的背诵会话 - {self.created_at.strftime('%Y-%m-%d %H:%M')}"

# 生成表代码
# makemigrations
# migrate
