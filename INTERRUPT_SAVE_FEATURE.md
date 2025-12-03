# 中途退出自动保存功能

## 功能概述

当程序在处理过程中被中断（Ctrl+C、网络故障、异常等）时，系统会自动保存已成功处理的订单数据到 `dataset.json` 文件。这确保了即使程序意外退出，已处理的数据也不会丢失。

## 工作原理

### 1. 自动保存机制

程序使用 Python 的 `try-except-finally` 结构来确保在任何情况下都会保存数据：

```python
try:
    # 处理图片...
except KeyboardInterrupt:
    # 用户中断 - 显示提示信息
    print("\n\n⚠ Process interrupted by user")
    logger.warning("Process interrupted by user - saving progress...")
    raise
except Exception as e:
    # 处理其他错误...
finally:
    # 无论如何都会执行 - 保存已处理的数据
    if self.dataset_builder._orders:
        dataset_path = self.config.output_dir / "dataset.json"
        self.dataset_builder.save(dataset_path)
```

### 2. 保存时机

- **正常完成**: 处理完所有图片后保存完整的 dataset.json
- **用户中断 (Ctrl+C)**: 立即保存已处理的订单数据
- **异常退出**: 在异常处理后保存已处理的订单数据
- **网络故障**: 保存故障前已成功处理的订单

### 3. 数据完整性

- 只保存**成功处理**的订单（包括生成图片和订单数据）
- 失败的订单不会被包含在 JSON 文件中
- 每次保存都会更新 metadata 中的时间戳和订单数量

## 使用场景

### 场景 1: 用户手动中断

```bash
$ python src/receipt_synthesizer.py

Processing images:
[████████████-----------------------------] 45/100 (45%) - Order 0045
  ✓ 0001: Generated successfully
  ✓ 0002: Generated successfully
  ...
  ✓ 0045: Generated successfully
^C  # 用户按 Ctrl+C

⚠ Process interrupted by user
Generating dataset.json... ✓
```

结果：
- `synthetic_data/` 目录包含 0001.png 到 0045.png
- `dataset.json` 包含 45 个订单的数据
- 下次运行时会从 0046 继续

### 场景 2: 网络故障

```bash
$ python src/receipt_synthesizer.py

Processing images:
[████████████████---------------------] 67/100 (67%) - Order 0067
  ✓ 0001: Generated successfully
  ...
  ✓ 0066: Generated successfully
  ✗ 0067: Network timeout after 3 retries
  # 网络完全断开，程序异常退出

Generating dataset.json... ✓
```

结果：
- `dataset.json` 包含 66 个成功的订单
- 订单 0067 失败，不包含在 JSON 中
- 下次运行时会跳过 0001-0066，重试 0067

### 场景 3: API 配额耗尽

```bash
$ python src/receipt_synthesizer.py

Processing images:
[████████████████████-----------------] 80/100 (80%) - Order 0080
  ✓ 0001: Generated successfully
  ...
  ✓ 0079: Generated successfully
  ✗ 0080: API rate limit exceeded
  # 继续处理其他订单...

Generating dataset.json... ✓

Summary:
==================================================
Total: 100
Successful: 79
Failed: 21
```

结果：
- `dataset.json` 包含 79 个成功的订单
- 21 个失败的订单不包含在 JSON 中
- 可以稍后重新运行来处理失败的订单

## 恢复功能配合使用

中途退出保存功能与恢复功能完美配合：

1. **第一次运行** - 处理到 45 个订单后中断
   - 保存 45 个订单到 dataset.json
   - 生成 45 个图片文件

2. **第二次运行** - 自动恢复
   - 检测到已存在 45 个图片
   - **自动加载现有的 dataset.json**（包含前45个订单）
   - 跳过 0001-0045
   - 从 0046 继续处理
   - 最终 dataset.json 包含所有 100 个订单（前45个 + 新55个）

### 重要改进：JSON数据持久化

系统现在会在resume模式下自动加载现有的 `dataset.json`：

```
第一次运行（中断）:
  - 处理: 0001-0045
  - dataset.json: 45个订单
  - 图片: 0001.png - 0045.png

第二次运行（resume）:
  - 加载现有 dataset.json（45个订单）✓
  - 检测已存在图片: 0001-0045
  - 处理: 0046-0100
  - 添加新订单到 dataset.json
  - 最终 dataset.json: 100个订单（完整）✓
```

这确保了：
- ✅ 已处理的订单数据永远不会丢失
- ✅ 每次resume都会保留之前的所有数据
- ✅ 最终的JSON包含所有成功处理的订单

## 技术实现

### 关键代码位置

- **主要逻辑**: `src/receipt_synthesizer.py` 的 `run()` 方法
- **数据保存**: `src/dataset_builder.py` 的 `save()` 方法
- **测试文件**: `src/test_interrupt_save.py`

### 测试覆盖

系统包含 3 个专门的测试来验证此功能：

1. `test_save_json_on_keyboard_interrupt` - 测试 Ctrl+C 中断时保存
2. `test_no_json_if_no_data_processed` - 测试没有数据时不创建文件
3. `test_save_json_on_partial_failure` - 测试部分失败时只保存成功的订单

所有测试都通过，确保功能的可靠性。

## 配置选项

无需额外配置，此功能默认启用。但你可以通过以下方式影响行为：

### 超时配置

在 `.env` 文件中设置 API 请求超时：

```bash
REQUEST_TIMEOUT=300  # 默认 300 秒（5 分钟）
```

如果模型响应较慢，可以增加此值以避免超时：

```bash
REQUEST_TIMEOUT=600  # 10 分钟
```

### 覆盖模式

使用 `--overwrite` 标志重新生成所有图片：

```bash
python src/receipt_synthesizer.py --overwrite
```

这会：
- 重新处理所有图片（即使已存在）
- 重新生成 dataset.json
- 覆盖现有文件

## 日志记录

所有保存操作都会被记录到日志文件：

```
[2024-12-03 10:30:45] [WARNING] Process interrupted by user - saving progress...
[2024-12-03 10:30:45] [INFO] Phase 6: Generating dataset JSON file
[2024-12-03 10:30:45] [INFO] Saving dataset with 45 orders to synthetic_data/dataset.json
[2024-12-03 10:30:45] [INFO] Dataset saved successfully to synthetic_data/dataset.json with 45 orders
```

查看日志：

```bash
# Windows
type logs\receipt_synthesizer_receipt_synthesizer.log

# Linux/Mac
cat logs/receipt_synthesizer_receipt_synthesizer.log
```

## 最佳实践

1. **定期检查进度**: 如果处理大量图片，定期查看输出目录确认进度
2. **保留日志**: 日志文件包含详细的错误信息，有助于诊断问题
3. **备份数据**: 在使用 `--overwrite` 前备份现有的 dataset.json
4. **网络稳定性**: 确保网络连接稳定，减少中断的可能性
5. **合理设置超时**: 根据模型速度调整 REQUEST_TIMEOUT 值

## 故障排除

### 问题: JSON 文件没有生成

**可能原因**:
- 没有任何订单成功处理
- 输出目录没有写权限

**解决方案**:
- 检查日志文件查看错误信息
- 确认至少有一个订单成功处理
- 检查输出目录的权限

### 问题: JSON 文件数据不完整

**可能原因**:
- 某些订单处理失败
- 这是正常行为 - 只保存成功的订单

**解决方案**:
- 查看日志中的失败订单列表
- 重新运行程序处理失败的订单
- 检查失败原因（网络、API 配额等）

## 总结

中途退出自动保存功能提供了：

✅ **数据安全**: 即使程序意外退出也不会丢失已处理的数据
✅ **无缝恢复**: 配合恢复功能，可以从任何中断点继续
✅ **零配置**: 默认启用，无需额外设置
✅ **完整测试**: 包含专门的测试确保可靠性
✅ **详细日志**: 所有操作都有日志记录

这使得处理大批量图片更加可靠和高效！
