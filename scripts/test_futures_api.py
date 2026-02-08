#!/usr/bin/env python3
"""
测试期货 API 功能

验证 API 对期货数据的支持
"""

import sys
sys.path.append('/Users/wink/Desktop/my_ai_agent/stock_trading_system')

from fastapi.testclient import TestClient
from stock_trading_system.api.server import app

def test_futures_api():
    """测试期货 API"""
    print("\n" + "="*80)
    print("测试期货 API 功能")
    print("="*80)

    client = TestClient(app)

    # 测试1: 获取中国期货列表
    print("\n[测试1] 获取中国期货列表...")
    try:
        response = client.get("/api/data/stocks?market=cn_futures")
        print(f"  状态码: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"  ✓ 成功获取 {len(data)} 个期货合约")
            print(f"  前 5 个: {data[:5]}")
        else:
            print(f"  ✗ 失败: {response.text}")
    except Exception as e:
        print(f"  ✗ 错误: {e}")

    # 测试2: 获取美国期货列表
    print("\n[测试2] 获取美国期货列表...")
    try:
        response = client.get("/api/data/stocks?market=us_futures")
        print(f"  状态码: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"  ✓ 成功获取 {len(data)} 个期货合约")
            print(f"  所有合约: {data}")
        else:
            print(f"  ✗ 失败: {response.text}")
    except Exception as e:
        print(f"  ✗ 错误: {e}")

    # 测试3: 获取中国期货日线数据
    print("\n[测试3] 获取中国期货日线数据 (AU0)...")
    try:
        response = client.get("/api/data/daily/AU0?market=cn_futures")
        print(f"  状态码: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"  ✓ 成功获取 {len(data)} 条数据")
            if data:
                print(f"  最新数据: {data[-1]}")
        else:
            print(f"  ✗ 失败: {response.text}")
    except Exception as e:
        print(f"  ✗ 错误: {e}")

    # 测试4: 获取美国期货日线数据
    print("\n[测试4] 获取美国期货日线数据 (CL=F)...")
    try:
        response = client.get("/api/data/daily/CL%3DF?market=us_futures")
        print(f"  状态码: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"  ✓ 成功获取 {len(data)} 条数据")
            if data:
                print(f"  最新数据: {data[-1]}")
        else:
            print(f"  ✗ 失败: {response.text}")
    except Exception as e:
        print(f"  ✗ 错误: {e}")

    # 测试5: 获取最新数据
    print("\n[测试5] 获取中国期货最新数据 (CU0)...")
    try:
        response = client.get("/api/data/latest/CU0?market=cn_futures")
        print(f"  状态码: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"  ✓ 成功获取最新数据")
            print(f"  数据: {data}")
        else:
            print(f"  ✗ 失败: {response.text}")
    except Exception as e:
        print(f"  ✗ 错误: {e}")

    print("\n" + "="*80)
    print("API 测试完成")
    print("="*80)


if __name__ == '__main__':
    test_futures_api()
