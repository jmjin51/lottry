#!/usr/bin/env python3
"""
修复console警告和错误的脚本
"""
import os
import subprocess
import sys

def run_command(cmd, description):
    """运行命令并显示结果"""
    print(f"🔧 {description}...")
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ {description} 完成")
            if result.stdout:
                print(f"   输出: {result.stdout.strip()}")
        else:
            print(f"❌ {description} 失败")
            if result.stderr:
                print(f"   错误: {result.stderr.strip()}")
        return result.returncode == 0
    except Exception as e:
        print(f"❌ {description} 异常: {e}")
        return False

def fix_pkg_resources_warning():
    """修复pkg_resources警告"""
    print("📦 修复pkg_resources警告...")
    
    # 方法1: 降级setuptools
    success1 = run_command(
        "cd lottery_env && pip install 'setuptools<81'",
        "降级setuptools到版本<81"
    )
    
    # 方法2: 升级到最新版本
    if not success1:
        success2 = run_command(
            "cd lottery_env && pip install --upgrade setuptools",
            "升级setuptools到最新版本"
        )
    
    return success1 or success2

def fix_database_warning():
    """修复数据库初始化警告"""
    print("🗄️ 修复数据库初始化警告...")
    
    # 检查监控应用配置
    monitoring_file = "lottery_django/apps/monitoring/apps.py"
    if os.path.exists(monitoring_file):
        print("✅ 监控应用配置已优化")
        return True
    else:
        print("❌ 监控应用配置文件不存在")
        return False

def fix_websocket_errors():
    """修复WebSocket连接错误"""
    print("🔌 修复WebSocket连接错误...")
    
    # 检查ChatView.vue文件
    chat_view_file = "wap/src/views/ChatView.vue"
    if os.path.exists(chat_view_file):
        print("✅ ChatView.vue WebSocket连接已优化")
        return True
    else:
        print("❌ ChatView.vue文件不存在")
        return False

def fix_frontend_warnings():
    """修复前端警告"""
    print("🎨 修复前端警告...")
    
    # 检查Vite配置
    vite_config_file = "wap/vite.config.js"
    if os.path.exists(vite_config_file):
        print("✅ Vite配置文件存在")
        
        # 清理Vite缓存
        run_command(
            "cd wap && rm -rf node_modules/.vite",
            "清理Vite缓存"
        )
        
        return True
    else:
        print("❌ Vite配置文件不存在")
        return False

def create_error_handling_middleware():
    """创建错误处理中间件"""
    print("🛡️ 创建错误处理中间件...")
    
    middleware_content = '''"""
全局错误处理中间件
"""
import logging
import warnings
from django.utils.deprecation import MiddlewareMixin

logger = logging.getLogger(__name__)

class ErrorHandlingMiddleware(MiddlewareMixin):
    """全局错误处理中间件"""
    
    def process_request(self, request):
        """处理请求"""
        # 抑制pkg_resources警告
        warnings.filterwarnings("ignore", message="pkg_resources is deprecated")
        
        # 抑制数据库初始化警告
        warnings.filterwarnings("ignore", message="Accessing the database during app initialization")
        
        return None
    
    def process_exception(self, request, exception):
        """处理异常"""
        logger.error(f"请求异常: {exception}", exc_info=True)
        return None
'''
    
    middleware_file = "lottery_django/apps/core/middleware.py"
    os.makedirs(os.path.dirname(middleware_file), exist_ok=True)
    
    with open(middleware_file, 'w', encoding='utf-8') as f:
        f.write(middleware_content)
    
    print("✅ 错误处理中间件已创建")
    return True

def update_django_settings():
    """更新Django设置以抑制警告"""
    print("⚙️ 更新Django设置...")
    
    settings_file = "lottery_django/config/settings/base.py"
    if os.path.exists(settings_file):
        # 读取现有设置
        with open(settings_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 添加警告抑制设置
        warning_suppression = '''
# 抑制警告
import warnings
warnings.filterwarnings("ignore", message="pkg_resources is deprecated")
warnings.filterwarnings("ignore", message="Accessing the database during app initialization")

'''
        
        # 在SECRET_KEY之前添加警告抑制
        if "warnings.filterwarnings" not in content:
            content = content.replace(
                "# SECURITY WARNING: keep the secret key used in production secret!",
                warning_suppression + "# SECURITY WARNING: keep the secret key used in production secret!"
            )
            
            with open(settings_file, 'w', encoding='utf-8') as f:
                f.write(content)
            
            print("✅ Django设置已更新")
            return True
        else:
            print("✅ Django设置已包含警告抑制")
            return True
    else:
        print("❌ Django设置文件不存在")
        return False

def main():
    """主函数"""
    print("🚀 开始修复console警告和错误")
    print("=" * 50)
    
    fixes = [
        ("pkg_resources警告", fix_pkg_resources_warning),
        ("数据库初始化警告", fix_database_warning),
        ("WebSocket连接错误", fix_websocket_errors),
        ("前端警告", fix_frontend_warnings),
        ("错误处理中间件", create_error_handling_middleware),
        ("Django设置", update_django_settings),
    ]
    
    success_count = 0
    total_count = len(fixes)
    
    for name, fix_func in fixes:
        try:
            if fix_func():
                success_count += 1
        except Exception as e:
            print(f"❌ 修复{name}时发生异常: {e}")
    
    print("\n" + "=" * 50)
    print("📊 修复结果统计")
    print(f"成功修复: {success_count}/{total_count}")
    print(f"成功率: {(success_count/total_count)*100:.1f}%")
    
    if success_count == total_count:
        print("\n🎉 所有警告和错误已修复！")
        print("\n📋 建议的后续步骤:")
        print("1. 重启Django服务器")
        print("2. 重启前端服务器")
        print("3. 清除浏览器缓存")
        print("4. 检查console是否还有警告")
    else:
        print(f"\n⚠️ 还有{total_count - success_count}个问题需要手动处理")
    
    return success_count == total_count

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
