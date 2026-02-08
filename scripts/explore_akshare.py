#!/usr/bin/env python3
"""
探索 AkShare 期货相关的 API 函数
"""

import akshare as ak
import inspect

print("AkShare 期货相关函数探索:")
print("="*80)

# 获取所有函数
all_funcs = [name for name in dir(ak) if not name.startswith('_') and callable(getattr(ak, name))]

# 筛选期货相关的函数
futures_funcs = [name for name in all_funcs if 'future' in name.lower()]

print(f"\n找到 {len(futures_funcs)} 个期货相关函数:")
print("-"*80)
for func_name in sorted(futures_funcs):
    func = getattr(ak, func_name)
    sig = inspect.signature(func) if callable(func) else ""
    doc = inspect.getdoc(func)
    if doc:
        first_line = doc.split('\n')[0][:80]
    else:
        first_line = "无文档"
    print(f"{func_name:50s} {first_line}")

# 详细测试几个关键函数
print("\n\n" + "="*80)
print("测试关键函数:")
print("="*80)

# 测试1: 获取期货列表
print("\n[测试1] 获取期货列表相关函数:")
test_funcs = [
    'futures品种列表',
    'futures_code_list',
    'futures_symbol_sina',
    'futures_contract_list_sina',
]

for func_pattern in test_funcs:
    matching = [f for f in futures_funcs if func_pattern in f.lower()]
    if matching:
        print(f"\n找到匹配: {matching}")
        for func_name in matching[:3]:  # 只测试前3个
            try:
                func = getattr(ak, func_name)
                print(f"  测试 {func_name}():")
                result = func()
                if isinstance(result, dict):
                    print(f"    返回字典，键: {list(result.keys())[:5]}")
                elif hasattr(result, 'head'):
                    print(f"    返回DataFrame，形状: {result.shape}")
                    print(f"    列名: {list(result.columns)[:10]}")
                    print(f"    示例数据:\n{result.head(3)}")
                else:
                    print(f"    返回类型: {type(result)}")
                    print(f"    内容: {str(result)[:200]}")
            except Exception as e:
                print(f"    ✗ 错误: {str(e)[:100]}")
    else:
        print(f"未找到包含 '{func_pattern}' 的函数")

# 测试2: 获取历史数据
print("\n\n[测试2] 获取历史数据相关函数:")
history_funcs = [f for f in futures_funcs if 'hist' in f.lower() or 'history' in f.lower() or 'daily' in f.lower()]
print(f"找到 {len(history_funcs)} 个历史数据相关函数:")
for func_name in sorted(history_funcs)[:10]:
    print(f"  - {func_name}")

# 测试3: 尝试几个最可能的历史数据函数
print("\n测试具体的历史数据获取:")
test_symbols = ['AU0', 'AU8888', 'au2406', 'AU2406']

for func_name in ['futures_zh_hist_sina', 'futures_zh_daily_sina', 'futures_zh_hist_spot']:
    if func_name in dir(ak):
        print(f"\n测试 {func_name}:")
        func = getattr(ak, func_name)
        sig = inspect.signature(func)
        print(f"  签名: {sig}")

        for symbol in test_symbols[:2]:  # 只测试前2个
            try:
                print(f"  - 尝试 symbol={symbol}:")
                result = func(symbol=symbol)
                if hasattr(result, 'head'):
                    print(f"    ✓ 成功！形状: {result.shape}")
                    print(f"    列名: {list(result.columns)}")
                    print(result.head(2))
                else:
                    print(f"    返回: {type(result)}")
                break
            except Exception as e:
                print(f"    ✗ {str(e)[:100]}")
