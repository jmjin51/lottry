#!/usr/bin/env python3
"""
缓存策略升级测试脚本
"""
import os
import sys
import django
import time
import json
from datetime import datetime, timedelta

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lottery_django.lottery_django.settings')
django.setup()

from apps.cache.enhanced_warmup import enhanced_cache_warmup
from apps.cache.enhanced_monitoring import enhanced_cache_monitor, enhanced_cache_alert
from apps.cache.multi_level_cache import multi_level_cache
from apps.cache.models import CacheWarmupLog, CacheMetrics, CacheAlert


def test_multi_level_cache():
    """测试多级缓存"""
    print("🧪 测试多级缓存...")
    
    try:
        # 测试基本操作
        test_key = f"test_multi_level_{int(time.time())}"
        test_value = {"test": "data", "timestamp": time.time()}
        
        # 设置缓存
        success = multi_level_cache.set(test_key, test_value, 60)
        print(f"  设置缓存: {'✅' if success else '❌'}")
        
        # 获取缓存
        retrieved_value = multi_level_cache.get(test_key)
        print(f"  获取缓存: {'✅' if retrieved_value == test_value else '❌'}")
        
        # 删除缓存
        success = multi_level_cache.delete(test_key)
        print(f"  删除缓存: {'✅' if success else '❌'}")
        
        return True
        
    except Exception as e:
        print(f"  ❌ 多级缓存测试失败: {e}")
        return False


def test_cache_warmup():
    """测试缓存预热"""
    print("🧪 测试缓存预热...")
    
    try:
        # 测试特定策略预热
        result = enhanced_cache_warmup.warmup_strategy('system_config')
        
        if result['success']:
            print(f"  ✅ 系统配置预热成功: {result['keys_warmed']} 键, {result['duration']:.2f}秒")
        else:
            print(f"  ❌ 系统配置预热失败: {result['error']}")
            return False
        
        # 测试用户档案预热
        result = enhanced_cache_warmup.warmup_strategy('user_profiles', {'limit': 10})
        
        if result['success']:
            print(f"  ✅ 用户档案预热成功: {result['keys_warmed']} 键, {result['duration']:.2f}秒")
        else:
            print(f"  ❌ 用户档案预热失败: {result['error']}")
            return False
        
        return True
        
    except Exception as e:
        print(f"  ❌ 缓存预热测试失败: {e}")
        return False


def test_cache_monitoring():
    """测试缓存监控"""
    print("🧪 测试缓存监控...")
    
    try:
        # 获取综合统计
        stats = enhanced_cache_monitor.get_comprehensive_stats()
        
        if 'error' in stats:
            print(f"  ❌ 获取缓存统计失败: {stats['error']}")
            return False
        
        # 显示基础指标
        basic = stats.get('basic', {})
        print(f"  📊 命中率: {basic.get('hit_rate', 0):.2f}%")
        print(f"  📊 总操作数: {basic.get('total_operations', 0)}")
        print(f"  📊 命中次数: {basic.get('hits', 0)}")
        print(f"  📊 未命中次数: {basic.get('misses', 0)}")
        
        # 显示性能指标
        performance = stats.get('performance', {})
        print(f"  ⚡ 平均响应时间: {performance.get('response_time_avg', 0):.2f}ms")
        print(f"  ⚡ 吞吐量: {performance.get('throughput', 0):.2f} ops/s")
        
        # 显示健康指标
        health = stats.get('health', {})
        print(f"  💚 健康分数: {health.get('health_score', 0)}")
        print(f"  💚 健康状态: {health.get('status', 'unknown')}")
        
        # 显示容量指标
        capacity = stats.get('capacity', {})
        print(f"  💾 缓存条目数: {capacity.get('cache_entries', 0)}")
        print(f"  💾 内存使用率: {capacity.get('memory_usage_percent', 0):.2f}%")
        
        return True
        
    except Exception as e:
        print(f"  ❌ 缓存监控测试失败: {e}")
        return False


def test_cache_alerts():
    """测试缓存告警"""
    print("🧪 测试缓存告警...")
    
    try:
        # 检查告警
        alerts = enhanced_cache_alert.check_all_alerts()
        
        if not alerts:
            print("  ✅ 无告警")
        else:
            print(f"  ⚠️ 发现 {len(alerts)} 个告警:")
            for alert in alerts:
                level_icon = "🔴" if alert['level'] == 'critical' else "🟡"
                print(f"    {level_icon} {alert['level'].upper()}: {alert['message']}")
        
        return True
        
    except Exception as e:
        print(f"  ❌ 缓存告警测试失败: {e}")
        return False


def test_cache_models():
    """测试缓存模型"""
    print("🧪 测试缓存模型...")
    
    try:
        # 测试CacheWarmupLog模型
        warmup_log = CacheWarmupLog.objects.create(
            warmup_type='test',
            strategy='test_strategy',
            total_keys=10,
            successful_keys=8,
            failed_keys=2,
            duration=1.5,
            success_rate=80.0,
            status='completed',
            started_at=timezone.now(),
            completed_at=timezone.now(),
        )
        print(f"  ✅ 创建预热日志: {warmup_log.id}")
        
        # 测试CacheMetrics模型
        today = timezone.now().date()
        metrics = CacheMetrics.objects.create(
            date=today,
            cache_type='redis',
            hits=100,
            misses=20,
            sets=50,
            deletes=10,
            total_operations=120,
            hit_rate=83.33,
            avg_response_time=5.5,
            memory_usage=1024000,
        )
        print(f"  ✅ 创建缓存指标: {metrics.id}")
        
        # 测试CacheAlert模型
        alert = CacheAlert.objects.create(
            alert_type='hit_rate_low',
            level='warning',
            message='缓存命中率过低: 70%',
            threshold=80,
            current_value=70,
        )
        print(f"  ✅ 创建缓存告警: {alert.id}")
        
        return True
        
    except Exception as e:
        print(f"  ❌ 缓存模型测试失败: {e}")
        return False


def test_cache_performance():
    """测试缓存性能"""
    print("🧪 测试缓存性能...")
    
    try:
        # 测试单次操作性能
        test_data = {'test': 'performance', 'timestamp': time.time()}
        test_key = f"perf_test_{int(time.time())}"
        
        # 写入性能测试
        write_start = time.time()
        success = multi_level_cache.set(test_key, test_data, 10)
        write_time = (time.time() - write_start) * 1000
        
        if not success:
            print("  ❌ 写入测试失败")
            return False
        
        # 读取性能测试
        read_start = time.time()
        retrieved = multi_level_cache.get(test_key)
        read_time = (time.time() - read_start) * 1000
        
        if retrieved != test_data:
            print("  ❌ 读取测试失败")
            return False
        
        # 删除性能测试
        delete_start = time.time()
        success = multi_level_cache.delete(test_key)
        delete_time = (time.time() - delete_start) * 1000
        
        if not success:
            print("  ❌ 删除测试失败")
            return False
        
        total_time = write_time + read_time + delete_time
        
        print(f"  ⚡ 写入时间: {write_time:.2f}ms")
        print(f"  ⚡ 读取时间: {read_time:.2f}ms")
        print(f"  ⚡ 删除时间: {delete_time:.2f}ms")
        print(f"  ⚡ 总时间: {total_time:.2f}ms")
        print(f"  ⚡ 操作/秒: {3000/total_time:.2f}")
        
        return True
        
    except Exception as e:
        print(f"  ❌ 缓存性能测试失败: {e}")
        return False


def test_cache_consistency():
    """测试缓存一致性"""
    print("🧪 测试缓存一致性...")
    
    try:
        # 测试版本化缓存键
        from apps.cache.multi_level_cache import cache_consistency
        
        test_key = f"consistency_test_{int(time.time())}"
        test_value = {"test": "consistency", "timestamp": time.time()}
        
        # 设置缓存
        versioned_key = cache_consistency.get_versioned_key(test_key)
        success = multi_level_cache.set(versioned_key, test_value, 60)
        
        if not success:
            print("  ❌ 设置版本化缓存失败")
            return False
        
        # 获取缓存
        retrieved = multi_level_cache.get(versioned_key)
        if retrieved != test_value:
            print("  ❌ 获取版本化缓存失败")
            return False
        
        # 失效缓存
        cache_consistency.invalidate_cache(test_key)
        
        # 检查新版本
        new_versioned_key = cache_consistency.get_versioned_key(test_key)
        if new_versioned_key == versioned_key:
            print("  ❌ 版本号未更新")
            return False
        
        print(f"  ✅ 缓存一致性测试通过")
        print(f"  📝 原版本键: {versioned_key}")
        print(f"  📝 新版本键: {new_versioned_key}")
        
        return True
        
    except Exception as e:
        print(f"  ❌ 缓存一致性测试失败: {e}")
        return False


def main():
    """主测试函数"""
    print("🚀 开始缓存策略升级测试...")
    print("=" * 50)
    
    test_results = []
    
    # 运行所有测试
    tests = [
        ("多级缓存", test_multi_level_cache),
        ("缓存预热", test_cache_warmup),
        ("缓存监控", test_cache_monitoring),
        ("缓存告警", test_cache_alerts),
        ("缓存模型", test_cache_models),
        ("缓存性能", test_cache_performance),
        ("缓存一致性", test_cache_consistency),
    ]
    
    for test_name, test_func in tests:
        print(f"\n{test_name}测试:")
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
