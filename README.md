# ENDjango - 英语单词学习系统

基于 Django 6.0 构建的英语单词学习管理系统，提供单词管理、学习背诵、练习测试等功能。

## 项目功能

### 账户管理
- 用户登录/登出
- 用户信息查看
- 用户账号注销

### 单词管理
- 单词列表展示（支持分页）
- 添加单个单词
- 批量添加单词
- 编辑单词信息
- 删除单词

### 单词学习
- 选择学习范围
- 单词背诵模式
- 查看单词释义和发音
- 记录学习统计（正确/错误次数）

### 单词练习
- 练习模式选择
- 单词测试功能
- 实时统计练习结果

### 学习会话
- 查看学习历史记录
- 删除学习会话
- 查看学习结果统计

## 技术栈

- **框架**: Django 6.0.1
- **数据库**: MySQL 8.0+
- **前端**: Bootstrap 3.4.1
- **图表**: ECharts
- **日期选择**: Bootstrap Datepicker

## 项目结构

```
ENDjango/
├── ENDjango/                # 项目配置目录
│   ├── __init__.py
│   ├── asgi.py
│   ├── settings.py          # Django 配置文件
│   ├── urls.py              # 路由配置
│   └── wsgi.py
├── apps/
│   └── english/             # 英语学习应用
│       ├── decorators/      # 装饰器
│       ├── middleware/      # 中间件
│       ├── migrations/      # 数据库迁移文件
│       ├── static/          # 静态资源
│       ├── templates/       # HTML 模板
│       ├── utils/           # 工具函数
│       ├── views/           # 视图函数
│       ├── __init__.py
│       ├── admin.py
│       ├── apps.py
│       ├── models.py        # 数据模型
│       └── tests.py
├── common/                  # 通用工具脚本
├── manage.py                # Django 管理脚本
└── .gitignore
```

## 数据模型

### Word（单词模型）
- word_id: 主键，自增
- spelling: 单词拼写
- phonetic: 音标
- meaning: 单词释义
- audio_us: 美式发音音频路径
- audio_uk: 英式发音音频路径

### WordMeaning（单词意义模型）
- meaning_id: 主键，自增
- word: 关联单词
- pos_type: 词性类型
- definition: 释义内容

### User（用户模型）
- user_id: 主键，自增
- name: 用户姓名
- password: 加密密码
- level: 用户权限等级（1-普通用户，2-管理员）
- is_logged_in: 登录状态
- current_session_key: 当前会话标识

### UserWordStudyRecord（用户单词学习记录）
- user: 关联用户
- word: 关联单词
- correct_count: 正确次数
- wrong_count: 错误次数

### UserStudySession（用户学习会话）
- session_id: UUID 主键
- user: 关联用户
- total_correct: 总正确数
- total_wrong: 总错误数
- created_at: 创建时间

## 快速开始

### 环境要求

- Python 3.10+
- MySQL 8.0+
- pip 包管理工具

### 安装步骤

1. **克隆项目**
   ```bash
   git clone <repository-url>
   cd ENDjango
   ```

2. **创建虚拟环境**
   ```bash
   python -m venv venv
   # Windows
   venv\Scripts\activate
   # Linux/Mac
   source venv/bin/activate
   ```

3. **安装依赖**
   ```bash
   pip install django==6.0.1
   pip install mysqlclient
   ```

4. **配置数据库**
   
   创建 MySQL 数据库：
   ```sql
   CREATE DATABASE EnApp CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```

   修改 `ENDjango/settings.py` 中的数据库配置：
   ```python
   DATABASES = {
       'default': {
           'ENGINE': 'django.db.backends.mysql',
           'NAME': 'EnApp',
           'USER': 'root',
           'PASSWORD': 'your_password',
           'HOST': '127.0.0.1',
           'PORT': '3306',
       }
   }
   ```

5. **执行数据库迁移**
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

6. **创建管理员用户**
   ```bash
   python manage.py createsuperuser
   ```

7. **启动开发服务器**
   ```bash
   python manage.py runserver 0.0.0.0:8000
   ```

### 访问地址

- 应用首页: http://localhost:8000/login/
- Django 管理后台: http://localhost:8000/admin/

## URL 路由

| 模块 | 路径 | 功能 |
|------|------|------|
| 账户 | /login/ | 用户登录 |
| 账户 | /logout/ | 用户登出 |
| 账户 | /user_info/ | 用户信息 |
| 账户 | /deactivate/ | 注销账户 |
| 单词 | /wordList/list/ | 单词列表 |
| 单词 | /wordList/add/ | 添加单词 |
| 单词 | /wordList/adds/ | 批量添加 |
| 单词 | /wordList/delete/ | 删除单词 |
| 单词 | /wordList/edit/ | 编辑单词 |
| 学习 | /wordStudy/select/ | 选择背诵范围 |
| 学习 | /wordStudy/study/ | 背诵页面 |
| 练习 | /wordPractice/select/ | 选择练习范围 |
| 练习 | /wordPractice/practice/ | 练习页面 |
| 会话 | /userSession/list/ | 会话列表 |
| 会话 | /userSession/result/ | 会话结果 |

## 中间件

- **LoginStatusCheckMiddleware**: 登录状态检查
- **PermissionMiddleware**: 权限验证

## 装饰器

- **user_access_control**: 用户访问控制装饰器

## 工具函数

- **encrypt.py**: 加密工具
- **form.py**: 表单处理
- **pagination.py**: 分页工具

## 许可证

MIT License

## 作者

ENDjango 开发团队