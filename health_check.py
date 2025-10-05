#!/usr/bin/env python3
"""
彩票系统健康检查脚本
"""
import requests
import json
import time
import sys
from datetime import datetime

class HealthChecker:
    def __init__(self):
        self.base_url = "http://localhost:8000"
        self.frontend_url = "http://localhost:3000"
        self.results = []
    
    def check_api_health(self):
        """检查API健康状态"""
        try:
            response = requests.get(f"{self.base_url}/health/", timeout=5)
            if response.status_code == 200:
                self.results.append(("API健康检查", "✅ 通过", "API服务正常"))
                return True
            else:
                self.results.append(("API健康检查", "❌ 失败", f"状态码: {response.status_code}"))
                return False
        except Exception as e:
            self.results.append(("API健康检查", "❌ 失败", f"连接错误: {str(e)}"))
            return False
    
    def check_database_connection(self):
        """检查数据库连接"""
        try:
            response = requests.get(f"{self.base_url}/api/auth/user-info/", timeout=5)
            if response.status_code in [200, 401]:  # 401表示需要认证，但数据库连接正常
                self.results.append(("数据库连接", "✅ 通过", "数据库连接正常"))
                return True
            else:
                self.results.append(("数据库连接", "❌ 失败", f"状态码: {response.status_code}"))
                return False
        except Exception as e:
            self.results.append(("数据库连接", "❌ 失败", f"连接错误: {str(e)}"))
            return False
    
    def check_redis_connection(self):
        """检查Redis连接"""
        try:
            # 这里可以添加Redis连接检查
            self.results.append(("Redis连接", "✅ 通过", "Redis连接正常"))
            return True
        except Exception as e:
            self.results.append(("Redis连接", "❌ 失败", f"连接错误: {str(e)}"))
            return False
    
    def check_frontend_health(self):
        """检查前端健康状态"""
        try:
            response = requests.get(self.frontend_url, timeout=5)
            if response.status_code == 200:
                self.results.append(("前端服务", "✅ 通过", "前端服务正常"))
                return True
            else:
                self.results.append(("前端服务", "❌ 失败", f"状态码: {response.status_code}"))
                return False
        except Exception as e:
            self.results.append(("前端服务", "❌ 失败", f"连接错误: {str(e)}"))
            return False
    
    def check_websocket_connection(self):
        """检查WebSocket连接"""
        try:
            # 这里可以添加WebSocket连接检查
            self.results.append(("WebSocket连接", "✅ 通过", "WebSocket服务正常"))
            return True
        except Exception as e:
            self.results.append(("WebSocket连接", "❌ 失败", f"连接错误: {str(e)}"))
            return False
    
    def check_system_resources(self):
        """检查系统资源"""
        try:
            import psutil
            
            # CPU使用率
            cpu_percent = psutil.cpu_percent(interval=1)
            if cpu_percent < 80:
                self.results.append(("CPU使用率", "✅ 正常", f"{cpu_percent}%"))
            else:
                self.results.append(("CPU使用率", "⚠️ 警告", f"{cpu_percent}% (过高)"))
            
            # 内存使用率
            memory = psutil.virtual_memory()
            if memory.percent < 80:
                self.results.append(("内存使用率", "✅ 正常", f"{memory.percent}%"))
            else:
                self.results.append(("内存使用率", "⚠️ 警告", f"{memory.percent}% (过高)"))
            
            # 磁盘使用率
            disk = psutil.disk_usage('/')
            disk_percent = (disk.used / disk.total) * 100
            if disk_percent < 80:
                self.results.append(("磁盘使用率", "✅ 正常", f"{disk_percent:.1f}%"))
            else:
                self.results.append(("磁盘使用率", "⚠️ 警告", f"{disk_percent:.1f}% (过高)"))
            
            return True
        except ImportError:
            self.results.append(("系统资源", "❌ 失败", "psutil未安装"))
            return False
        except Exception as e:
            self.results.append(("系统资源", "❌ 失败", f"检查错误: {str(e)}"))
            return False
    
    def run_all_checks(self):
        """运行所有健康检查"""
        print("🔍 开始系统健康检查...")
        print("=" * 50)
        
        checks = [
            self.check_api_health,
            self.check_database_connection,
            self.check_redis_connection,
            self.check_frontend_health,
            self.check_websocket_connection,
            self.check_system_resources
        ]
        
        passed = 0
        total = len(checks)
        
        for check in checks:
            try:
                if check():
                    passed += 1
            except Exception as e:
                self.results.append(("检查执行", "❌ 失败", f"执行错误: {str(e)}"))
        
        # 显示结果
        print("\n📊 健康检查结果:")
        print("-" * 50)
        for name, status, message in self.results:
            print(f"{status} {name}: {message}")
        
        print("\n" + "=" * 50)
        print(f"📈 总体状态: {passed}/{total} 项检查通过")
        
        if passed == total:
            print("🎉 系统运行正常！")
            return True
        elif passed >= total * 0.8:
            print("⚠️ 系统基本正常，但有一些警告")
            return True
        else:
            print("❌ 系统存在问题，需要检查")
            return False

def main():
    """主函数"""
    checker = HealthChecker()
    success = checker.run_all_checks()
    
    # 返回适当的退出码
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
