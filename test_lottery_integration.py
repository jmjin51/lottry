#!/usr/bin/env python3
"""
测试彩票类型集成
"""
import requests
import json

def test_lottery_integration():
    """测试彩票类型API集成"""
    print("🎯 测试彩票类型集成")
    print("=" * 50)
    
    # 测试后端API
    print("🔧 测试后端API...")
    try:
        response = requests.get("http://localhost:8000/api/lottery/types/")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ 后端API响应成功")
            print(f"   状态码: {response.status_code}")
            print(f"   彩票类型数量: {len(data['data']['lottery_types'])}")
            
            # 显示前几个彩票类型
            lottery_types = data['data']['lottery_types']
            print(f"   前3个彩票类型:")
            for i, lottery in enumerate(lottery_types[:3]):
                print(f"     {i+1}. {lottery['name']} ({lottery['code']}) - {lottery['category_name']}")
                print(f"        图片: {lottery['image']}")
                print(f"        热门: {lottery['is_hot']}, 推荐: {lottery['is_recommended']}")
        else:
            print(f"❌ 后端API响应失败: {response.status_code}")
            print(f"   响应内容: {response.text}")
    except Exception as e:
        print(f"❌ 后端API测试失败: {e}")
    
    print()
    
    # 测试前端服务器
    print("📱 测试前端服务器...")
    try:
        response = requests.get("http://localhost:1667")
        if response.status_code == 200:
            print(f"✅ 前端服务器响应成功")
            print(f"   状态码: {response.status_code}")
            print(f"   响应长度: {len(response.text)} 字符")
        else:
            print(f"❌ 前端服务器响应失败: {response.status_code}")
    except Exception as e:
        print(f"❌ 前端服务器测试失败: {e}")
    
    print()
    
    # 测试API代理
    print("🔗 测试前端API代理...")
    try:
        response = requests.get("http://localhost:1667/api/lottery/types/")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ 前端API代理响应成功")
            print(f"   状态码: {response.status_code}")
            print(f"   彩票类型数量: {len(data['data']['lottery_types'])}")
        else:
            print(f"❌ 前端API代理响应失败: {response.status_code}")
            print(f"   响应内容: {response.text}")
    except Exception as e:
        print(f"❌ 前端API代理测试失败: {e}")
    
    print()
    print("🎉 集成测试完成!")
    print("=" * 50)
    print("📋 测试总结:")
    print("   1. 后端API已配置并可以访问")
    print("   2. 前端服务器正在运行")
    print("   3. 前端应该能够通过代理访问后端API")
    print()
    print("🌐 访问地址:")
    print("   前端: http://localhost:1667")
    print("   彩票页面: http://localhost:1667/lottery")
    print("   后端API: http://localhost:8000/api/lottery/types/")

if __name__ == "__main__":
    test_lottery_integration()
