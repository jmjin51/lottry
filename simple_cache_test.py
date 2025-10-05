#!/usr/bin/env python3
"""
简化的缓存策略升级测试
"""
import os
import sys
import time

# 添加项目路径
sys.path.insert(0, '/Users/glod_bar/Documents/data/lottry/lottery_django')

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lottery_django.settings')

import django
django.setup()

def test_cache_files():
    """测试缓存文件是否存在"""
    print("🧪 测试缓存策略升级文件...")
    
    cache_files = [
        'apps/cache/multi_level_cache.py',
        'apps/cache/enhanced_warmup.py', 
        'apps/cache/enhanced_monitoring.py',
        'apps/cache/models.py',
        'apps/cache/upgrade_views.py',
        'apps/cache/management/commands/cache_upgrade.py',
    ]
    
    all_exist = True
    for file_path in cache_files:
        full_path = f'/Users/glod_bar/Documents/data/lottry/lottery_django/{file_path}'
        if os.path.exists(full_path):
            print(f"  ✅ {file_path}")
        else:
            print(f"  ❌ {file_path}")
            all_exist = False
    
    return all_exist

def test_cache_imports():
    """测试缓存模块导入"""
    print("\n🧪 测试缓存模块导入...")
    
    try:
        from apps.cache.multi_level_cache import multi_level_cache
        print("  ✅ 多级缓存模块导入成功")
    except Exception as e:
        print(f"  ❌ 多级缓存模块导入失败: {e}")
        return False
    
    try:
        from apps.cache.enhanced_warmup import enhanced_cache_warmup
        print("  ✅ 增强预热模块导入成功")
    except Exception as e:
        print(f"  ❌ 增强预热模块导入失败: {e}")
        return False
    
    try:
        from apps.cache.enhanced_monitoring import enhanced_cache_monitor
        print("  ✅ 增强监控模块导入成功")
    except Exception as e:
        print(f"  ❌ 增强监控模块导入失败: {e}")
        return False
    
    try:
        from apps.cache.models import CacheWarmupLog, CacheMetrics, CacheAlert
        print("  ✅ 缓存模型导入成功")
    except Exception as e:
        print(f"  ❌ 缓存模型导入失败: {e}")
        return False
    
    return True

def test_basic_cache_operations():
    """测试基本缓存操作"""
    print("\n🧪 测试基本缓存操作...")
    
    try:
        from apps.cache.multi_level_cache import multi_level_cache
        
        # 测试设置缓存
        test_key = f"test_{int(time.time())}"
        test_value = {"test": "data", "timestamp": time.time()}
        
        success = multi_level_cache.set(test_key, test_value, 60)
        if success:
            print("  ✅ 缓存设置成功")
        else:
            print("  ❌ 缓存设置失败")
            return False
        
        # 测试获取缓存
        retrieved = multi_level_cache.get(test_key)
        if retrieved == test_value:
            print("  ✅ 缓存获取成功")
        else:
            print("  ❌ 缓存获取失败")
            return False
        
        # 测试删除缓存
        success = multi_level_cache.delete(test_key)
        if success:
            print("  ✅ 缓存删除成功")
        else:
            print("  ❌ 缓存删除失败")
            return False
        
        return True
        
    except Exception as e:
        print(f"  ❌ 基本缓存操作失败: {e}")
        return False

def test_cache_warmup():
    """测试缓存预热"""
    print("\n🧪 测试缓存预热...")
    
    try:
        from apps.cache.enhanced_warmup import enhanced_cache_warmup
        
        # 测试系统配置预热
        result = enhanced_cache_warmup.warmup_strategy('system_config')
        
        if result['success']:
            print(f"  ✅ 系统配置预热成功: {result['keys_warmed']} 键")
        else:
            print(f"  ❌ 系统配置预热失败: {result['error']}")
            return False
        
        return True
        
    except Exception as e:
        print(f"  ❌ 缓存预热测试失败: {e}")
        return False

def test_cache_monitoring():
    """测试缓存监控"""
    print("\n🧪 测试缓存监控...")
    
    try:
        from apps.cache.enhanced_monitoring import enhanced_cache_monitor
        
        # 获取缓存统计
        stats = enhanced_cache_monitor.get_comprehensive_stats()
        
        if 'error' in stats:
            print(f"  ❌ 获取缓存统计失败: {stats['error']}")
            return False
        
        # 显示基础指标
        basic = stats.get('basic', {})
        print(f"  📊 命中率: {basic.get('hit_rate', 0):.2f}%")
        print(f"  📊 总操作数: {basic.get('total_operations', 0)}")
        
        # 显示健康指标
        health = stats.get('health', {})
        print(f"  💚 健康分数: {health.get('health_score', 0)}")
        print(f"  💚 健康状态: {health.get('status', 'unknown')}")
        
        return True
        
    except Exception as e:
        print(f"  ❌ 缓存监控测试失败: {e}")
        return False

def main():
    """主测试函数"""
    print("🚀 开始缓存策略升级测试...")
    print("=" * 50)
    
    test_results = []
    
    # 运行所有测试
    tests = [
        ("缓存文件检查", test_cache_files),
        ("缓存模块导入", test_cache_imports),
        ("基本缓存操作", test_basic_cache_operations),
        ("缓存预热", test_cache_warmup),
        ("缓存监控", test_cache_monitoring),
    ]
    
    for test_name, test_func in tests:
        print(f"\n{test_name}:")
        try:
            result = test_func()
            test_results.append((test_name, result))
        except Exception as e:
            print(f"  ❌ {test_name}测试异常: {e}")
            test_results.append((test_name, False))
    
    # 显示测试结果
    print("\n" + "=" * 50)
    print("📊 测试结果汇总:")
    
    passed = 0
    total = len(test_results)
    
    for test_name, result in test_results:
        status_icon = "✅" if result else "❌"
        print(f"  {status_icon} {test_name}: {'通过' if result else '失败'}")
        if result:
            passed += 1
    
    print(f"\n🎯 总体结果: {passed}/{total} 测试通过")
    
    if passed == total:
        print("🎉 所有测试通过！缓存策略升级成功！")
        return True
    else:
        print("⚠️ 部分测试失败，请检查相关功能")
        return False

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
