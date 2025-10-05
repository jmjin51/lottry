#!/usr/bin/env python
"""
PostgreSQL数据备份策略
"""
import os
import subprocess
import datetime
import shutil
from pathlib import Path

# 备份配置
BACKUP_DIR = Path("/Users/glod_bar/Documents/data/lottry/backups")
DB_NAME = "lottery_django"
DB_USER = "lottery_user"
DB_HOST = "localhost"
DB_PORT = "5432"

def create_backup_dir():
    """创建备份目录"""
    BACKUP_DIR.mkdir(exist_ok=True)
    print(f"备份目录: {BACKUP_DIR}")

def full_backup():
    """完整数据库备份"""
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_file = BACKUP_DIR / f"lottery_django_full_{timestamp}.sql"
    
    # 使用pg_dump进行完整备份
    cmd = [
        "pg_dump",
        "-h", DB_HOST,
        "-p", DB_PORT,
        "-U", DB_USER,
        "-d", DB_NAME,
        "-f", str(backup_file),
        "--verbose",
        "--no-password"
    ]
    
    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True)
        print(f"✅ 完整备份完成: {backup_file}")
        return backup_file
    except subprocess.CalledProcessError as e:
        print(f"❌ 完整备份失败: {e}")
        return None

def schema_only_backup():
    """仅模式备份（表结构）"""
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_file = BACKUP_DIR / f"lottery_django_schema_{timestamp}.sql"
    
    cmd = [
        "pg_dump",
        "-h", DB_HOST,
        "-p", DB_PORT,
        "-U", DB_USER,
        "-d", DB_NAME,
        "-f", str(backup_file),
        "--schema-only",
        "--verbose",
        "--no-password"
    ]
    
    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True)
        print(f"✅ 模式备份完成: {backup_file}")
        return backup_file
    except subprocess.CalledProcessError as e:
        print(f"❌ 模式备份失败: {e}")
        return None

def data_only_backup():
    """仅数据备份"""
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_file = BACKUP_DIR / f"lottery_django_data_{timestamp}.sql"
    
    cmd = [
        "pg_dump",
        "-h", DB_HOST,
        "-p", DB_PORT,
        "-U", DB_USER,
        "-d", DB_NAME,
        "-f", str(backup_file),
        "--data-only",
        "--verbose",
        "--no-password"
    ]
    
    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True)
        print(f"✅ 数据备份完成: {backup_file}")
        return backup_file
    except subprocess.CalledProcessError as e:
        print(f"❌ 数据备份失败: {e}")
        return None

def compress_backup(backup_file):
    """压缩备份文件"""
    if backup_file and backup_file.exists():
        compressed_file = backup_file.with_suffix('.sql.gz')
        cmd = ["gzip", "-c", str(backup_file)]
        
        try:
            with open(compressed_file, 'wb') as f:
                subprocess.run(cmd, stdout=f, check=True)
            
            # 删除原文件
            backup_file.unlink()
            print(f"✅ 备份文件已压缩: {compressed_file}")
            return compressed_file
        except subprocess.CalledProcessError as e:
            print(f"❌ 压缩失败: {e}")
            return backup_file
    return backup_file

def cleanup_old_backups(days=7):
    """清理旧备份文件"""
    cutoff_date = datetime.datetime.now() - datetime.timedelta(days=days)
    deleted_count = 0
    
    for backup_file in BACKUP_DIR.glob("*.sql*"):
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
        import gzip
        temp_file = backup_file.with_suffix('')
        with gzip.open(backup_file, 'rb') as f_in:
            with open(temp_file, 'wb') as f_out:
                shutil.copyfileobj(f_in, f_out)
        backup_file = temp_file
    
    cmd = [
        "psql",
        "-h", DB_HOST,
        "-p", DB_PORT,
        "-U", DB_USER,
        "-d", DB_NAME,
        "-f", str(backup_file)
    ]
    
    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True)
        print(f"✅ 备份恢复完成: {backup_file}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ 备份恢复失败: {e}")
        return False

def list_backups():
    """列出所有备份文件"""
    backups = list(BACKUP_DIR.glob("*.sql*"))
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
# PostgreSQL自动备份脚本
# 每天凌晨2点执行完整备份

export PGPASSWORD=lottery_pass

# 创建备份目录
mkdir -p {BACKUP_DIR}

# 执行完整备份
pg_dump -h {DB_HOST} -p {DB_PORT} -U {DB_USER} -d {DB_NAME} \\
    -f {BACKUP_DIR}/lottery_django_$(date +%Y%m%d_%H%M%S).sql \\
    --verbose

# 压缩备份文件
gzip {BACKUP_DIR}/lottery_django_$(date +%Y%m%d_%H%M%S).sql

# 清理7天前的备份
find {BACKUP_DIR} -name "*.sql.gz" -mtime +7 -delete

echo "备份完成: $(date)"
"""
    
    with open(schedule_script, 'w') as f:
        f.write(script_content)
    
    # 设置执行权限
    os.chmod(schedule_script, 0o755)
    print(f"✅ 备份计划脚本创建完成: {schedule_script}")

if __name__ == "__main__":
    print("🚀 开始PostgreSQL备份策略设置...")
    
    # 创建备份目录
    create_backup_dir()
    
    # 执行完整备份
    print("\n📦 执行完整备份...")
    backup_file = full_backup()
    
    if backup_file:
        # 压缩备份
        print("\n🗜️ 压缩备份文件...")
        compressed_file = compress_backup(backup_file)
        
        # 清理旧备份
        print("\n🧹 清理旧备份...")
        cleanup_old_backups()
        
        # 创建备份计划
        print("\n📅 创建备份计划...")
        create_backup_schedule()
        
        # 列出备份文件
        print("\n📁 当前备份文件:")
        list_backups()
        
        print("\n🎉 PostgreSQL备份策略设置完成！")
        print(f"备份目录: {BACKUP_DIR}")
        print("建议设置crontab定时任务:")
        print("0 2 * * * /Users/glod_bar/Documents/data/lottry/backups/backup_schedule.sh")
    else:
        print("❌ 备份设置失败！")
