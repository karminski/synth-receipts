"""
演示 JSON Resume 功能

这个脚本演示了当程序中断后，resume时如何加载和保留现有的JSON数据。
"""

import json
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from dataset_builder import DatasetBuilder
from models import OrderData, FoodItem


def demo_json_resume():
    """演示JSON resume功能"""
    
    print("=" * 60)
    print("JSON Resume 功能演示")
    print("=" * 60)
    print()
    
    # 创建临时目录
    output_dir = Path("demo_output")
    output_dir.mkdir(exist_ok=True)
    json_path = output_dir / "dataset.json"
    
    # 场景1: 第一次运行（模拟中断）
    print("场景1: 第一次运行 - 处理3个订单后中断")
    print("-" * 60)
    
    builder1 = DatasetBuilder()
    
    # 添加3个订单
    for i in range(1, 4):
        order = OrderData(
            order_id=f"000{i}",
            phone_number=f"138****{1234+i}",
            food_items=[
                FoodItem(name=f"菜品{i}A", price=20 + i),
                FoodItem(name=f"菜品{i}B", price=10 + i)
            ],
            total_price=30 + 2*i
        )
        builder1.add_order(order, f"000{i}.png")
        print(f"  ✓ 添加订单 000{i}")
    
    # 保存（模拟中断时的自动保存）
    builder1.save(json_path)
    print(f"\n  💾 保存到 {json_path}")
    print(f"  📊 包含 {len(builder1._orders)} 个订单")
    
    # 显示保存的内容
    with open(json_path, 'r', encoding='utf-8') as f:
        data1 = json.load(f)
    print(f"\n  JSON内容预览:")
    print(f"    - 订单数量: {data1['metadata']['total_orders']}")
    print(f"    - 订单ID: {[o['order_id'] for o in data1['orders']]}")
    
    print()
    print("=" * 60)
    print()
    
    # 场景2: 第二次运行（resume）
    print("场景2: 第二次运行 - Resume模式")
    print("-" * 60)
    
    builder2 = DatasetBuilder()
    
    # 加载现有数据
    loaded_count = builder2.load_existing(json_path)
    print(f"  📂 加载现有 dataset.json")
    print(f"  ✓ 成功加载 {loaded_count} 个订单")
    print(f"  📋 当前订单: {[o['order_id'] for o in builder2._orders]}")
    
    print()
    print("  继续处理新订单...")
    
    # 添加新订单（4-6）
    for i in range(4, 7):
        order = OrderData(
            order_id=f"000{i}",
            phone_number=f"138****{1234+i}",
            food_items=[
                FoodItem(name=f"菜品{i}A", price=20 + i),
                FoodItem(name=f"菜品{i}B", price=10 + i)
            ],
            total_price=30 + 2*i
        )
        builder2.add_order(order, f"000{i}.png")
        print(f"  ✓ 添加订单 000{i}")
    
    # 保存完整数据
    builder2.save(json_path)
    print(f"\n  💾 保存到 {json_path}")
    print(f"  📊 包含 {len(builder2._orders)} 个订单")
    
    # 显示最终内容
    with open(json_path, 'r', encoding='utf-8') as f:
        data2 = json.load(f)
    print(f"\n  最终JSON内容:")
    print(f"    - 订单数量: {data2['metadata']['total_orders']}")
    print(f"    - 订单ID: {[o['order_id'] for o in data2['orders']]}")
    
    print()
    print("=" * 60)
    print()
    
    # 验证数据完整性
    print("验证数据完整性:")
    print("-" * 60)
    
    all_order_ids = [o['order_id'] for o in data2['orders']]
    expected_ids = [f"000{i}" for i in range(1, 7)]
    
    if all_order_ids == expected_ids:
        print("  ✅ 所有订单数据完整保留")
        print(f"  ✅ 第一次运行的订单 (0001-0003) 已保留")
        print(f"  ✅ 第二次运行的订单 (0004-0006) 已添加")
        print(f"  ✅ 最终包含所有 {len(all_order_ids)} 个订单")
    else:
        print("  ❌ 数据不完整")
        print(f"  期望: {expected_ids}")
        print(f"  实际: {all_order_ids}")
    
    print()
    print("=" * 60)
    print()
    
    # 显示第一个和最后一个订单的详细信息
    print("订单详情示例:")
    print("-" * 60)
    
    first_order = data2['orders'][0]
    print(f"\n第一个订单 (来自第一次运行):")
    print(f"  订单ID: {first_order['order_id']}")
    print(f"  电话: {first_order['phone_number']}")
    print(f"  菜品: {[item['name'] for item in first_order['food_items']]}")
    print(f"  总价: ¥{first_order['total_price']}")
    
    last_order = data2['orders'][-1]
    print(f"\n最后一个订单 (来自第二次运行):")
    print(f"  订单ID: {last_order['order_id']}")
    print(f"  电话: {last_order['phone_number']}")
    print(f"  菜品: {[item['name'] for item in last_order['food_items']]}")
    print(f"  总价: ¥{last_order['total_price']}")
    
    print()
    print("=" * 60)
    print("演示完成！")
    print(f"输出文件: {json_path}")
    print("=" * 60)


if __name__ == "__main__":
    demo_json_resume()
