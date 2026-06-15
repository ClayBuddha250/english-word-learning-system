from django import forms

from apps.english.models import User, Word
from apps.english.utils.encrypt import md5


class LoginForm(forms.ModelForm):
    """ 登录字段 """

    class Meta:
        model = User
        fields = ['name', 'password']

    def clean_password(self):
        """ 对输入的密码加密后再上传后台 """
        password = self.cleaned_data.get('password')
        if password is None:
            raise forms.ValidationError('密码不能为空')

        return md5(password)

    # 赋予属性
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # 循环ModelForm中所有字段,为每个字段插件设置
        for name, field in self.fields.items():
            field.widget.attrs = {
                "class": "form-control",
                "placeholder": field.label,
            }


class WordForm(forms.ModelForm):
    """ 单词字段 """

    class Meta:
        model = Word
        fields = '__all__'

    # 赋予属性
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # 循环ModelForm中所有字段,为每个字段插件设置
        for name, field in self.fields.items():
            field.widget.attrs = {
                "class": "form-control",
                "placeholder": field.label,
            }


class ReciteForm(forms.Form):
    """单词背诵配置表单"""

    # 背诵方式选择字段
    RECITE_METHOD_CHOICES = [
        ('spell', '背诵拼写'),
        ('meaning', '背诵中文'),
        ('random', '随机'),
    ]

    recite_method = forms.ChoiceField(
        label='选择单词背诵方式',
        choices=RECITE_METHOD_CHOICES,
        initial='spell',
        widget=forms.Select(attrs={
            'id': 'recite-method',
        })
    )

    # 单词选择方式字段
    WORD_SELECTION_CHOICES = [
        ('once', '所有单词出现一次(一轮结束)'),
        ('random_forever', '随机挑选单词(永久循环)'),
    ]

    word_selection = forms.ChoiceField(
        label='选择单词选择方式',
        choices=WORD_SELECTION_CHOICES,
        initial='once',
        widget=forms.Select(attrs={
            'id': 'word-selection',
        })
    )

    # 背诵起点字段
    start_index = forms.IntegerField(
        label='输入背诵起点',
        min_value=1,
        initial=1,
        widget=forms.NumberInput(attrs={
            'placeholder': '输入整型数字',
            'id': 'start-index',
        }),
    )

    # 背诵范围字段
    range_length = forms.IntegerField(
        label='输入背诵范围',
        min_value=1,
        initial=10,
        widget=forms.NumberInput(attrs={
            'placeholder': '输入整型数字',
            'id': 'range-length',
        }),
    )

    # 赋予属性
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # 循环ModelForm中所有字段,为每个字段插件设置
        for name, field in self.fields.items():
            field.widget.attrs = {
                "class": "form-control",
                "placeholder": field.label,
            }


class PracticeForm(forms.Form):
    """ 单词练习配置表单 """
    # 单词选择方式字段
    WORD_SELECTION_CHOICES = [
        ('once', '所有单词出现一次(一轮结束)'),
        ('forever', '顺序挑选单词(永久循环)'),
    ]

    word_selection = forms.ChoiceField(
        label='选择单词选择方式',
        choices=WORD_SELECTION_CHOICES,
        initial='once',
        widget=forms.Select(attrs={
            'id': 'word-selection',
        })
    )

    # 背诵起点字段
    start_index = forms.IntegerField(
        label='输入练习起点',
        min_value=1,
        initial=1,
        widget=forms.NumberInput(attrs={
            'placeholder': '输入整型数字',
            'id': 'start-index',
        }),
    )

    # 背诵范围字段
    range_length = forms.IntegerField(
        label='输入练习范围',
        min_value=1,
        initial=10,
        widget=forms.NumberInput(attrs={
            'placeholder': '输入整型数字',
            'id': 'range-length',
        }),
    )

    # 赋予属性
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # 循环ModelForm中所有字段,为每个字段插件设置
        for name, field in self.fields.items():
            field.widget.attrs = {
                "class": "form-control",
                "placeholder": field.label,
            }
