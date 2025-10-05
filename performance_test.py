#!/usr/bin/env python3
"""
彩票系统性能测试脚本
"""
import requests
import time
import json
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import statistics

class PerformanceTester:
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
        self.results = []
    
    def test_endpoint(self, endpoint, method="GET", data=None, headers=None):
        """测试单个端点"""
        url = f"{self.base_url}{endpoint}"
        start_time = time.time()
        
        try:
            if method == "GET":
                response = requests.get(url, headers=headers, timeout=10)
            elif method == "POST":
                response = requests.post(url, json=data, headers=headers, timeout=10)
            
            end_time = time.time()
            response_time = (end_time - start_time) * 1000  # 转换为毫秒
            
            return {
                'endpoint': endpoint,
                'method': method,
                'status_code': response.status_code,
                'response_time': response_time,
                'success': 200 <= response.status_code < 400
            }
        except Exception as e:
            end_time = time.time()
            response_time = (end_time - start_time) * 1000
            return {
                'endpoint': endpoint,
                'method': method,
                'status_code': 0,
                'response_time': response_time,
                'success': False,
                'error': str(e)
            }
    
    def test_concurrent_requests(self, endpoint, num_requests=10, max_workers=5):
        """测试并发请求"""
        print(f"🚀 测试端点: {endpoint}")
        print(f"📊 并发数: {num_workers}, 总请求数: {num_requests}")
        
        results = []
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [executor.submit(self.test_endpoint, endpoint) for _ in range(num_requests)]
            
            for future in as_completed(futures):
                result = future.result()
                results.append(result)
        
        # 分析结果
        successful_requests = [r for r in results if r['success']]
        failed_requests = [r for r in results if not r['success']]
        
        if successful_requests:
            response_times = [r['response_time'] for r in successful_requests]
            avg_response_time = statistics.mean(response_times)
            min_response_time = min(response_times)
            max_response_time = max(response_times)
            p95_response_time = statistics.quantiles(response_times, n=20)[18]  # 95th percentile
        else:
            avg_response_time = min_response_time = max_response_time = p95_response_time = 0
        
        success_rate = len(successful_requests) / len(results) * 100
        
        print(f"✅ 成功请求: {len(successful_requests)}/{len(results)} ({success_rate:.1f}%)")
        print(f"⏱️ 平均响应时间: {avg_response_time:.2f}ms")
        print(f"⏱️ 最小响应时间: {min_response_time:.2f}ms")
        print(f"⏱️ 最大响应时间: {max_response_time:.2f}ms")
        print(f"⏱️ 95%响应时间: {p95_response_time:.2f}ms")
        
        if failed_requests:
            print(f"❌ 失败请求: {len(failed_requests)}")
            for req in failed_requests[:3]:  # 只显示前3个错误
                print(f"   - {req.get('error', 'Unknown error')}")
        
        return {
            'endpoint': endpoint,
            'total_requests': len(results),
            'successful_requests': len(successful_requests),
            'failed_requests': len(failed_requests),
            'success_rate': success_rate,
            'avg_response_time': avg_response_time,
            'min_response_time': min_response_time,
            'max_response_time': max_response_time,
            'p95_response_time': p95_response_time
        }
    
    def test_load_scenarios(self):
        """测试不同负载场景"""
        print("🎯 开始性能测试...")
        print("=" * 60)
        
        # 测试场景
        scenarios = [
            {
                'name': '轻负载测试',
                'endpoints': [
                    '/api/betting/bet-types/',
                    '/api/betting/statistics/',
                    '/api/auth/user-info/'
                ],
                'concurrent_users': 5,
                'requests_per_user': 10
            },
            {
                'name': '中等负载测试',
                'endpoints': [
                    '/api/betting/bet-types/',
                    '/api/betting/statistics/',
                    '/api/auth/user-info/',
                    '/api/chat/rooms/1/messages/'
                ],
                'concurrent_users': 10,
                'requests_per_user': 20
            },
            {
                'name': '高负载测试',
                'endpoints': [
                    '/api/betting/bet-types/',
                    '/api/betting/statistics/',
                    '/api/auth/user-info/',
                    '/api/chat/rooms/1/messages/',
                    '/api/payments/payment-methods/'
                ],
                'concurrent_users': 20,
                'requests_per_user': 30
            }
        ]
        
        all_results = []
        
        for scenario in scenarios:
            print(f"\n📋 {scenario['name']}")
            print("-" * 40)
            
            scenario_results = []
            
            for endpoint in scenario['endpoints']:
                result = self.test_concurrent_requests(
                    endpoint,
                    num_requests=scenario['requests_per_user'],
                    max_workers=scenario['concurrent_users']
                )
                scenario_results.append(result)
                time.sleep(1)  # 间隔1秒
            
            # 计算场景总体结果
            total_requests = sum(r['total_requests'] for r in scenario_results)
            total_successful = sum(r['successful_requests'] for r in scenario_results)
            avg_success_rate = sum(r['success_rate'] for r in scenario_results) / len(scenario_results)
            avg_response_time = sum(r['avg_response_time'] for r in scenario_results) / len(scenario_results)
            
            scenario_summary = {
                'scenario': scenario['name'],
                'total_requests': total_requests,
                'total_successful': total_successful,
                'avg_success_rate': avg_success_rate,
                'avg_response_time': avg_response_time
            }
            
            all_results.append(scenario_summary)
            
            print(f"\n📊 场景总结:")
            print(f"   总请求数: {total_requests}")
            print(f"   成功请求: {total_successful}")
            print(f"   平均成功率: {avg_success_rate:.1f}%")
            print(f"   平均响应时间: {avg_response_time:.2f}ms")
        
        return all_results
    
    def test_stress_scenario(self):
        """压力测试场景"""
        print("\n🔥 压力测试场景")
        print("-" * 40)
        
        # 高并发压力测试
        endpoints = [
            '/api/betting/bet-types/',
            '/api/betting/statistics/',
            '/api/auth/user-info/'
        ]
        
        stress_results = []
        
        for endpoint in endpoints:
            print(f"\n💥 压力测试: {endpoint}")
            result = self.test_concurrent_requests(
                endpoint,
                num_requests=100,
                max_workers=50
            )
            stress_results.append(result)
            time.sleep(2)  # 间隔2秒
        
        return stress_results
    
    def generate_report(self, results):
        """生成测试报告"""
        print("\n" + "=" * 60)
        print("📊 性能测试报告")
        print("=" * 60)
        
        for result in results:
            print(f"\n📋 {result['scenario']}")
            print(f"   总请求数: {result['total_requests']}")
            print(f"   成功请求: {result['total_successful']}")
            print(f"   成功率: {result['avg_success_rate']:.1f}%")
            print(f"   平均响应时间: {result['avg_response_time']:.2f}ms")
            
            # 性能评级
            if result['avg_success_rate'] >= 95 and result['avg_response_time'] <= 500:
                grade = "🟢 优秀"
            elif result['avg_success_rate'] >= 90 and result['avg_response_time'] <= 1000:
                grade = "🟡 良好"
            elif result['avg_success_rate'] >= 80 and result['avg_response_time'] <= 2000:
                grade = "🟠 一般"
            else:
                grade = "🔴 需要优化"
            
            print(f"   性能评级: {grade}")
        
        print("\n💡 优化建议:")
        print("   1. 如果响应时间过长，考虑添加缓存")
        print("   2. 如果成功率低，检查数据库连接池配置")
        print("   3. 如果并发性能差，考虑负载均衡")
        print("   4. 监控系统资源使用情况")

def main():
    """主函数"""
    tester = PerformanceTester()
    
    try:
        # 运行负载测试
        results = tester.test_load_scenarios()
        
        # 运行压力测试
        stress_results = tester.test_stress_scenario()
        
        # 生成报告
        tester.generate_report(results)
        
    except KeyboardInterrupt:
        print("\n⏹️ 测试被用户中断")
    except Exception as e:
        print(f"\n❌ 测试过程中发生错误: {e}")

if __name__ == "__main__":
    main()
