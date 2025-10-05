#!/bin/bash

# 激活虚拟环境
source ../lottery_env/bin/activate

# 设置环境变量
export DJANGO_SETTINGS_MODULE=config.settings.development

# 启动 Celery Worker
celery -A lottery_django worker -l info -Q lottery -n lottery@%h
