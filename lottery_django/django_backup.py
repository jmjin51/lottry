#!/usr/bin/env python
"""
Django数据备份策略
使用Django的dumpdata命令进行备份
"""
import os
import subprocess
import datetime
import json
import gzip
from pathlib import Path

# 备份配置
BACKUP_DIR = Path("/Users/glod_bar/Documents/data/lottry/backups")
PROJECT_DIR = Path("/Users/glod_bar/Documents/data/lottry/lottery_django")

def create_backup_dir():
    """创建备份目录"""
    BACKUP_DIR.mkdir(exist_ok=True)
    print(f"备份目录: {BACKUP_DIR}")

def full_backup():
    """完整数据备份"""
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_file = BACKUP_DIR / f"lottery_django_full_{timestamp}.json"
    
    cmd = [
        "python", "manage.py", "dumpdata",
        "--format=json",
        "--indent=2",
        "--output", str(backup_file)
    ]
    
    try:
        result = subprocess.run(cmd, cwd=PROJECT_DIR, check=True, capture_output=True, text=True)
        print(f"✅ 完整备份完成: {backup_file}")
        return backup_file
    except subprocess.CalledProcessError as e:
        print(f"❌ 完整备份失败: {e}")
        print(f"错误输出: {e.stderr}")
        return None

def app_backup(app_name):
    """单个应用备份"""
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_file = BACKUP_DIR / f"lottery_django_{app_name}_{timestamp}.json"
    
    cmd = [
        "python", "manage.py", "dumpdata", app_name,
        "--format=json",
        "--indent=2",
        "--output", str(backup_file)
    ]
    
    try:
        result = subprocess.run(cmd, cwd=PROJECT_DIR, check=True, capture_output=True, text=True)
        print(f"✅ {app_name}应用备份完成: {backup_file}")
        return backup_file
    except subprocess.CalledProcessError as e:
        print(f"❌ {app_name}应用备份失败: {e}")
        return None

def compress_backup(backup_file):
    """压缩备份文件"""
    if backup_file and backup_file.exists():
        compressed_file = backup_file.with_suffix('.json.gz')
        
        try:
            with open(backup_file, 'rb') as f_in:
                with gzip.open(compressed_file, 'wb') as f_out:
                    f_out.writelines(f_in)
            
            # 删除原文件
            backup_file.unlink()
            print(f"✅ 备份文件已压缩: {compressed_file}")
            return compressed_file
        except Exception as e:
            print(f"❌ 压缩失败: {e}")
            return backup_file
    return backup_file

def cleanup_old_backups(days=7):
    """清理旧备份文件"""
    cutoff_date = datetime.datetime.now() - datetime.timedelta(days=days)
    deleted_count = 0
    
    for backup_file in BACKUP_DIR.glob("*.json*"):
        if backup_file.stat().st_mtime < cutoff_date.timestamp():
            backup_file.unlink()
            deleted_count += 1
            print(f"🗑️ 删除旧备份: {backup_file.name}")
    
    print(f"✅ 清理完成，删除了 {deleted_count} 个旧备份文件")

def restore_backup(backup_file):
    """恢复备份"""
    if not backup_file.exists():
        print(f"❌ 备份文件不存在: {backup_file}")
        return False
    
    # 如果是压缩文件，先解压
    if backup_file.suffix == '.gz':
        temp_file = backup_file.with_suffix('')
        with gzip.open(backup_file, 'rb') as f_in:
            with open(temp_file, 'wb') as f_out:
                f_out.write(f_in.read())
        backup_file = temp_file
    
    cmd = [
        "python", "manage.py", "loaddata", str(backup_file)
    ]
    
    try:
        result = subprocess.run(cmd, cwd=PROJECT_DIR, check=True, capture_output=True, text=True)
        print(f"✅ 备份恢复完成: {backup_file}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ 备份恢复失败: {e}")
        return False

def list_backups():
    """列出所有备份文件"""
    backups = list(BACKUP_DIR.glob("*.json*"))
    if not backups:
        print("📁 没有找到备份文件")
        return
    
    print("📁 备份文件列表:")
    for backup in sorted(backups, key=lambda x: x.stat().st_mtime, reverse=True):
        size = backup.stat().st_size
        size_mb = size / (1024 * 1024)
        mtime = datetime.datetime.fromtimestamp(backup.stat().st_mtime)
        print(f"  - {backup.name} ({size_mb:.2f}MB) - {mtime.strftime('%Y-%m-%d %H:%M:%S')}")

def create_backup_schedule():
    """创建备份计划脚本"""
    schedule_script = BACKUP_DIR / "backup_schedule.sh"
    
    script_content = f"""#!/bin/bash
# Django自动备份脚本
# 每天凌晨2点执行完整备份

cd {PROJECT_DIR}

# 创建备份目录
mkdir -p {BACKUP_DIR}

# 执行完整备份
python manage.py dumpdata --format=json --indent=2 \\
    --output {BACKUP_DIR}/lottery_django_$(date +%Y%m%d_%H%M%S).json

# 压缩备份文件
gzip {BACKUP_DIR}/lottery_django_$(date +%Y%m%d_%H%M%S).json

# 清理7天前的备份
find {BACKUP_DIR} -name "*.json.gz" -mtime +7 -delete

echo "备份完成: $(date)"
"""
    
    with open(schedule_script, 'w') as f:
        f.write(script_content)
    
    # 设置执行权限
    os.chmod(schedule_script, 0o755)
    print(f"✅ 备份计划脚本创建完成: {schedule_script}")

def backup_critical_apps():
    """备份关键应用"""
    critical_apps = [
        'users',
        'payments', 
        'chat',
        'betting'
    ]
    
    print("\n📦 备份关键应用...")
    for app in critical_apps:
        app_backup(app)

if __name__ == "__main__":
    print("🚀 开始Django备份策略设置...")
    
    # 创建备份目录
    create_backup_dir()
    
    # 执行完整备份
    print("\n📦 执行完整备份...")
    backup_file = full_backup()
    
    if backup_file:
        # 压缩备份
        print("\n🗜️ 压缩备份文件...")
        compressed_file = compress_backup(backup_file)
        
        # 备份关键应用
        backup_critical_apps()
        
        # 清理旧备份
        print("\n🧹 清理旧备份...")
        cleanup_old_backups()
        
        # 创建备份计划
        print("\n📅 创建备份计划...")
        create_backup_schedule()
        
        # 列出备份文件
        print("\n📁 当前备份文件:")
        list_backups()
        
        print("\n🎉 Django备份策略设置完成！")
        print(f"备份目录: {BACKUP_DIR}")
        print("建议设置crontab定时任务:")
        print("0 2 * * * /Users/glod_bar/Documents/data/lottry/backups/backup_schedule.sh")
    else:
        print("❌ 备份设置失败！")
