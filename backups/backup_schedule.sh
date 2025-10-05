#!/bin/bash
# Django自动备份脚本
# 每天凌晨2点执行完整备份

cd /Users/glod_bar/Documents/data/lottry/lottery_django

# 创建备份目录
mkdir -p /Users/glod_bar/Documents/data/lottry/backups

# 执行完整备份
python manage.py dumpdata --format=json --indent=2 \
    --output /Users/glod_bar/Documents/data/lottry/backups/lottery_django_$(date +%Y%m%d_%H%M%S).json

# 压缩备份文件
gzip /Users/glod_bar/Documents/data/lottry/backups/lottery_django_$(date +%Y%m%d_%H%M%S).json

# 清理7天前的备份
find /Users/glod_bar/Documents/data/lottry/backups -name "*.json.gz" -mtime +7 -delete

echo "备份完成: $(date)"
