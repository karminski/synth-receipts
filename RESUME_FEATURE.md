# 中断继续功能 (Resume Feature)

## 功能概述

Receipt Image Synthesizer 现在支持中断继续功能，允许你在处理过程中断后从上次停止的地方继续，而不需要重新生成已经完成的图片。

## 主要特性

### 1. 默认行为：自动跳过已存在的图片

- 系统会自动检测输出目录中已经生成的图片
- 只处理尚未生成的订单
- 节省时间和 API 调用成本

### 2. 覆盖模式：强制重新生成

- 使用 `--overwrite` 参数可以强制重新生成所有图片
- 适用于需要更新所有图片的场景

## 使用方法

### 场景 1：首次运行

```bash
python src/receipt_synthesizer.py
```

输出：
```
Receipt Image Synthesizer v1.0
==================================================

Scanning images... Found 100 images ✓
Initializing Gemini API... ✓

Processing images:
[████████████████████████████████████████] 100/100 (100%) - Order 0100
  ✓ 0001: Generated successfully
  ✓ 0002: Generated successfully
  ...
```

### 场景 2：中断后继续

假设处理在订单 0045 时中断（网络问题、Ctrl+C、电源故障等），只需再次运行相同的命令：

```bash
python src/receipt_synthesizer.py
```

输出：
```
Receipt Image Synthesizer v1.0
==================================================

Scanning images... Found 100 images ✓
Initializing Gemini API... ✓
Resume mode: Found 45 existing images, will skip them

Processing images:
[████████████████████████████████████████] 100/100 (100%) - Order 0100
  ⊙ 0001: Skipped (already exists)
  ⊙ 0002: Skipped (already exists)
  ...
  ⊙ 0045: Skipped (already exists)
  ✓ 0046: Generated successfully
  ✓ 0047: Generated successfully
  ...
```

### 场景 3：强制重新生成所有图片

如果你想重新生成所有图片（例如，更新了 prompt 生成逻辑）：

```bash
python src/receipt_synthesizer.py --overwrite
```

输出：
```
Receipt Image Synthesizer v1.0
==================================================

Scanning images... Found 100 images ✓
Initializing Gemini API... ✓
Overwrite mode: Will regenerate all existing images

Processing images:
[████████████████████████████████████████] 100/100 (100%) - Order 0100
  ✓ 0001: Generated successfully
  ✓ 0002: Generated successfully
  ...
```

## 技术实现

### 1. 检测已存在的图片

系统在处理前会扫描输出目录：

```python
def _check_existing_images(self) -> set:
    """检查哪些订单 ID 已经有生成的图片"""
    existing_ids = set()
    
    if not self.config.output_dir.exists():
        return existing_ids
    
    # 扫描输出目录中的 PNG 文件
    for img_path in self.config.output_dir.glob("*.png"):
        # 从文件名提取订单 ID（例如 "0001.png" -> "0001"）
        order_id = img_path.stem
        if order_id.isdigit() and len(order_id) == 4:
            existing_ids.add(order_id)
    
    return existing_ids
```

### 2. 跳过已存在的订单

在处理循环中，系统会检查每个订单是否已存在：

```python
# 如果图片已存在且不在覆盖模式，则跳过
if not self.config.overwrite and order_id in existing_images:
    print(f"\r  ⊙ {order_id}: Skipped (already exists)")
    logger.info(f"Order {order_id}: Skipped (already exists)")
    self.successful_orders.append(order_id)
    continue
```

### 3. 配置选项

在 `Config` 模型中添加了 `overwrite` 参数：

```python
@dataclass
class Config:
    api_key: str
    source_dir: Path
    output_dir: Path
    recipe_file: Optional[Path] = None
    model_name: str = "gemini-2.0-flash-exp"
    overwrite: bool = False  # 新增：默认不覆盖
```

## 命令行选项

```bash
python src/receipt_synthesizer.py --help
```

输出：
```
usage: receipt_synthesizer [-h] [--source SOURCE] [--output OUTPUT] [--overwrite] [--version]

Receipt Image Synthesizer - Convert English receipts to Chinese synthetic receipts

options:
  -h, --help       show this help message and exit
  --source SOURCE  Source directory containing original images
  --output OUTPUT  Output directory for synthetic images and dataset
  --overwrite      Overwrite existing images (default: skip existing images)
  --version        show program's version number and exit
```

## 优势

1. **节省时间**：不需要重新处理已完成的图片
2. **节省成本**：减少不必要的 API 调用
3. **容错性强**：可以从任何中断点恢复
4. **灵活性高**：可以选择跳过或覆盖已存在的图片

## 测试

运行测试以验证功能：

```bash
# 运行所有测试
pytest src/ -v

# 只运行中断继续功能的测试
pytest src/test_resume_functionality.py -v
```

测试覆盖：
- ✓ 检测空目录
- ✓ 检测已存在的图片
- ✓ 配置默认值
- ✓ 配置显式设置
- ✓ 在运行中跳过已存在的图片

## 示例场景

### 场景：处理 100 张图片时网络中断

1. **第一次运行**（在订单 0045 时中断）：
   ```bash
   python src/receipt_synthesizer.py
   # 成功处理：0001-0045
   # 网络中断
   ```

2. **第二次运行**（自动继续）：
   ```bash
   python src/receipt_synthesizer.py
   # 跳过：0001-0045（已存在）
   # 处理：0046-0100
   ```

3. **结果**：
   - 所有 100 张图片都已生成
   - 没有重复的 API 调用
   - 节省了时间和成本

## 注意事项

1. **文件命名**：系统通过文件名识别已存在的订单（格式：`0001.png` 到 `0100.png`）
2. **部分文件**：如果某个订单的图片生成失败，下次运行时会重新尝试
3. **数据集文件**：`dataset.json` 会在每次运行结束时重新生成，包含所有成功的订单

## 相关文件

- `src/receipt_synthesizer.py` - 主程序，包含中断继续逻辑
- `src/models.py` - 配置模型，包含 `overwrite` 参数
- `src/test_resume_functionality.py` - 功能测试
- `demo_resume_feature.py` - 演示脚本
- `README.md` - 用户文档

## 更新日志

- **2024-12-03**: 添加中断继续功能
  - 默认跳过已存在的图片
  - 添加 `--overwrite` 参数强制覆盖
  - 更新文档和测试
