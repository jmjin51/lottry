#!/usr/bin/env python3
"""
彩票系统运维脚本
"""
import os
import sys
import subprocess
import time
import json
from datetime import datetime, timedelta

class OpsManager:
    def __init__(self):
        self.project_root = "/Users/glod_bar/Documents/data/lottry"
        self.django_dir = f"{self.project_root}/lottery_django"
        self.frontend_dir = f"{self.project_root}/wap"
        
    def run_command(self, command, cwd=None):
        """执行命令"""
        try:
            result = subprocess.run(
                command, 
                shell=True, 
                cwd=cwd or self.project_root,
                capture_output=True, 
                text=True, 
                timeout=300
            )
            return result.returncode == 0, result.stdout, result.stderr
        except subprocess.TimeoutExpired:
            return False, "", "命令执行超时"
        except Exception as e:
            return False, "", str(e)
    
    def check_system_status(self):
        """检查系统状态"""
        print("🔍 检查系统状态...")
        
        # 检查Django服务
        success, stdout, stderr = self.run_command("curl -s http://localhost:8000/health/")
        if success and "healthy" in stdout:
            print("✅ Django服务正常")
        else:
            print("❌ Django服务异常")
        
        # 检查前端服务
        success, stdout, stderr = self.run_command("curl -s http://localhost:3000/")
        if success:
            print("✅ 前端服务正常")
        else:
            print("❌ 前端服务异常")
        
        # 检查数据库
        success, stdout, stderr = self.run_command(
            "cd lottery_django && python manage.py dbshell -c 'SELECT 1;'"
        )
        if success:
            print("✅ 数据库连接正常")
        else:
            print("❌ 数据库连接异常")
        
        # 检查Redis
        success, stdout, stderr = self.run_command("redis-cli ping")
        if success and "PONG" in stdout:
            print("✅ Redis服务正常")
        else:
            print("❌ Redis服务异常")
    
    def backup_database(self):
        """备份数据库"""
        print("💾 开始数据库备份...")
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_file = f"backup_{timestamp}.json"
        
        success, stdout, stderr = self.run_command(
            f"cd lottery_django && python manage.py dumpdata --natural-foreign --natural-primary --indent 2 > ../backups/{backup_file}"
        )
        
        if success:
            print(f"✅ 数据库备份成功: {backup_file}")
            return backup_file
        else:
            print(f"❌ 数据库备份失败: {stderr}")
            return None
    
    def restore_database(self, backup_file):
        """恢复数据库"""
        print(f"🔄 开始恢复数据库: {backup_file}")
        
        if not os.path.exists(f"backups/{backup_file}"):
            print(f"❌ 备份文件不存在: {backup_file}")
            return False
        
        success, stdout, stderr = self.run_command(
            f"cd lottery_django && python manage.py loaddata ../backups/{backup_file}"
        )
        
        if success:
            print("✅ 数据库恢复成功")
            return True
        else:
            print(f"❌ 数据库恢复失败: {stderr}")
            return False
    
    def run_migrations(self):
        """运行数据库迁移"""
        print("🔄 运行数据库迁移...")
        
        success, stdout, stderr = self.run_command(
            "cd lottery_django && python manage.py migrate"
        )
        
        if success:
            print("✅ 数据库迁移成功")
            return True
        else:
            print(f"❌ 数据库迁移失败: {stderr}")
            return False
    
    def collect_static_files(self):
        """收集静态文件"""
        print("📁 收集静态文件...")
        
        success, stdout, stderr = self.run_command(
            "cd lottery_django && python manage.py collectstatic --noinput"
        )
        
        if success:
            print("✅ 静态文件收集成功")
            return True
        else:
            print(f"❌ 静态文件收集失败: {stderr}")
            return False
    
    def restart_services(self):
        """重启服务"""
        print("🔄 重启服务...")
        
        # 重启Django服务
        print("重启Django服务...")
        self.run_command("pkill -f 'python.*manage.py.*runserver'")
        time.sleep(2)
        
        # 启动Django服务
        success, stdout, stderr = self.run_command(
            "cd lottery_django && nohup python manage.py runserver 0.0.0.0:8000 > django.log 2>&1 &"
        )
        
        if success:
            print("✅ Django服务重启成功")
        else:
            print(f"❌ Django服务重启失败: {stderr}")
        
        # 重启前端服务
        print("重启前端服务...")
        self.run_command("pkill -f 'npm.*run.*dev'")
        time.sleep(2)
        
        # 启动前端服务
        success, stdout, stderr = self.run_command(
            "cd wap && nohup npm run dev > frontend.log 2>&1 &"
        )
        
        if success:
            print("✅ 前端服务重启成功")
        else:
            print(f"❌ 前端服务重启失败: {stderr}")
    
    def update_system(self):
        """更新系统"""
        print("🔄 开始系统更新...")
        
        # 拉取最新代码
        print("拉取最新代码...")
        success, stdout, stderr = self.run_command("git pull")
        if not success:
            print(f"❌ 代码拉取失败: {stderr}")
            return False
        
        # 安装Python依赖
        print("安装Python依赖...")
        success, stdout, stderr = self.run_command(
            "cd lottery_django && pip install -r requirements.txt"
        )
        if not success:
            print(f"❌ Python依赖安装失败: {stderr}")
            return False
        
        # 安装前端依赖
        print("安装前端依赖...")
        success, stdout, stderr = self.run_command(
            "cd wap && npm install"
        )
        if not success:
            print(f"❌ 前端依赖安装失败: {stderr}")
            return False
        
        # 运行数据库迁移
        if not self.run_migrations():
            return False
        
        # 收集静态文件
        if not self.collect_static_files():
            return False
        
        # 重启服务
        self.restart_services()
        
        print("✅ 系统更新完成")
        return True
    
    def monitor_logs(self, service="all", lines=50):
        """监控日志"""
        print(f"📊 监控日志 (最近{lines}行)...")
        
        if service in ["all", "django"]:
            print("\n🐍 Django日志:")
            success, stdout, stderr = self.run_command(f"tail -n {lines} lottery_django/django.log")
            if success:
                print(stdout)
            else:
                print("❌ 无法读取Django日志")
        
        if service in ["all", "frontend"]:
            print("\n🌐 前端日志:")
            success, stdout, stderr = self.run_command(f"tail -n {lines} wap/frontend.log")
            if success:
                print(stdout)
            else:
                print("❌ 无法读取前端日志")
        
        if service in ["all", "nginx"]:
            print("\n🌐 Nginx日志:")
            success, stdout, stderr = self.run_command(f"tail -n {lines} /var/log/nginx/access.log")
            if success:
                print(stdout)
            else:
                print("❌ 无法读取Nginx日志")
    
    def cleanup_system(self):
        """清理系统"""
        print("🧹 开始系统清理...")
        
        # 清理日志文件
        print("清理日志文件...")
        self.run_command("find . -name '*.log' -mtime +7 -delete")
        
        # 清理临时文件
        print("清理临时文件...")
        self.run_command("find . -name '__pycache__' -type d -exec rm -rf {} +")
        self.run_command("find . -name '*.pyc' -delete")
        
        # 清理备份文件（保留最近7天）
        print("清理旧备份文件...")
        self.run_command("find backups/ -name 'backup_*.json' -mtime +7 -delete")
        
        print("✅ 系统清理完成")
    
    def show_system_info(self):
        """显示系统信息"""
        print("📊 系统信息:")
        print("-" * 40)
        
        # 系统时间
        print(f"🕐 当前时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # 磁盘使用情况
        success, stdout, stderr = self.run_command("df -h .")
        if success:
            print(f"💾 磁盘使用情况:\n{stdout}")
        
        # 内存使用情况
        success, stdout, stderr = self.run_command("free -h")
        if success:
            print(f"🧠 内存使用情况:\n{stdout}")
        
        # 进程信息
        success, stdout, stderr = self.run_command("ps aux | grep -E '(python|node|nginx)' | grep -v grep")
        if success:
            print(f"⚙️ 相关进程:\n{stdout}")
    
    def interactive_menu(self):
        """交互式菜单"""
        while True:
            print("\n" + "=" * 50)
            print("🎯 彩票系统运维管理")
            print("=" * 50)
            print("1. 检查系统状态")
            print("2. 备份数据库")
            print("3. 恢复数据库")
            print("4. 运行数据库迁移")
            print("5. 收集静态文件")
            print("6. 重启服务")
            print("7. 更新系统")
            print("8. 监控日志")
            print("9. 清理系统")
            print("10. 显示系统信息")
            print("0. 退出")
            print("-" * 50)
            
            choice = input("请选择操作 (0-10): ").strip()
            
            if choice == "0":
                print("👋 再见！")
                break
            elif choice == "1":
                self.check_system_status()
            elif choice == "2":
                self.backup_database()
            elif choice == "3":
                backup_file = input("请输入备份文件名: ").strip()
                self.restore_database(backup_file)
            elif choice == "4":
                self.run_migrations()
            elif choice == "5":
                self.collect_static_files()
            elif choice == "6":
                self.restart_services()
            elif choice == "7":
                self.update_system()
            elif choice == "8":
                service = input("选择服务 (all/django/frontend/nginx): ").strip() or "all"
                lines = input("显示行数 (默认50): ").strip() or "50"
                self.monitor_logs(service, int(lines))
            elif choice == "9":
                self.cleanup_system()
            elif choice == "10":
                self.show_system_info()
            else:
                print("❌ 无效选择，请重试")
            
            input("\n按回车键继续...")

def main():
    """主函数"""
    ops = OpsManager()
    
    if len(sys.argv) > 1:
        # 命令行模式
        command = sys.argv[1]
        if command == "status":
            ops.check_system_status()
        elif command == "backup":
            ops.backup_database()
        elif command == "restart":
            ops.restart_services()
        elif command == "update":
            ops.update_system()
        elif command == "logs":
            service = sys.argv[2] if len(sys.argv) > 2 else "all"
            lines = sys.argv[3] if len(sys.argv) > 3 else "50"
            ops.monitor_logs(service, int(lines))
        else:
            print("❌ 未知命令")
            print("可用命令: status, backup, restart, update, logs")
    else:
        # 交互式模式
        ops.interactive_menu()

if __name__ == "__main__":
    main()
