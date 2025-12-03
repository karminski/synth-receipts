# Design Document

## Overview

小票图像合成系统是一个Python命令行应用程序，用于批量生成中文小票训练数据。系统采用管道式架构，依次执行图像读取、prompt生成、API调用、图像保存和数据集生成五个主要步骤。系统使用Google Gemini API的图像编辑能力，将英文小票图像转换为包含中文订单信息的合成图像。

## Architecture

系统采用单进程顺序处理架构，主要组件包括：

```
┌─────────────────────────────────────────────────────────┐
│                    Main CLI Application                  │
│                  (receipt_synthesizer.py)                │
└────────────┬────────────────────────────────────────────┘
             │
             ├──> ImageLoader (读取original_data图像)
             │
             ├──> PromptGenerator (调用RecipePromptGenerator)
             │
             ├──> GeminiClient (调用Gemini API)
             │
             ├──> ImageSaver (保存synthetic_data图像)
             │
             └──> DatasetBuilder (生成dataset.json)
```

### 处理流程

1. **初始化阶段**: 加载环境配置，验证API密钥，创建输出目录
2. **图像扫描阶段**: 扫描original_data目录，验证图像数量为100
3. **批处理阶段**: 对每张图像执行以下步骤：
   - 生成订单号（0001-0100）
   - 调用RecipePromptGenerator生成prompt
   - 上传图像和prompt到Gemini API
   - 接收并保存合成图像
   - 提取并记录订单数据
4. **数据集生成阶段**: 将所有订单数据写入dataset.json
5. **报告阶段**: 显示处理摘要和错误报告

## Components and Interfaces

### 1. ImageLoader

**职责**: 扫描和加载原始图像文件

**接口**:
```python
class ImageLoader:
    def __init__(self, source_dir: Path):
        """初始化图像加载器"""
        
    def scan_images(self) -> List[Path]:
        """扫描目录并返回排序后的图像路径列表"""
        
    def validate_count(self, images: List[Path], expected: int = 100) -> bool:
        """验证图像数量"""
```

### 2. PromptGenerator

**职责**: 封装RecipePromptGenerator，生成订单prompt并提取结构化数据

**接口**:
```python
class PromptGenerator:
    def __init__(self, recipe_file_path: Optional[Path] = None):
        """初始化prompt生成器"""
        
    def generate(self, order_id: str) -> Tuple[str, OrderData]:
        """生成prompt并返回prompt文本和结构化订单数据"""
        
@dataclass
class OrderData:
    order_id: str
    phone_number: str
    food_items: List[FoodItem]
    total_price: int
    
@dataclass
class FoodItem:
    name: str
    price: int
```

### 3. GeminiClient

**职责**: 封装Gemini API调用，处理图像上传和编辑

**接口**:
```python
class GeminiClient:
    def __init__(self, api_key: str, model_name: str = "gemini-2.0-flash-exp"):
        """初始化Gemini客户端"""
        
    def edit_image(self, image_path: Path, prompt: str) -> bytes:
        """上传图像和prompt，返回编辑后的图像数据"""
        
    def _retry_with_backoff(self, func: Callable, max_retries: int = 3) -> Any:
        """带指数退避的重试机制"""
```

**API调用说明**:
- 使用Google Gemini Python SDK (`google-generativeai`)
- 模型: `gemini-2.0-flash-exp` (支持图像理解和生成)
- 输入: 图像文件 + 文本prompt
- 输出: 编辑后的图像数据

### 4. ImageSaver

**职责**: 保存合成图像到文件系统

**接口**:
```python
class ImageSaver:
    def __init__(self, output_dir: Path):
        """初始化图像保存器"""
        
    def save(self, image_data: bytes, order_id: str) -> Path:
        """保存图像并返回文件路径"""
        
    def ensure_output_dir(self) -> None:
        """确保输出目录存在"""
```

### 5. DatasetBuilder

**职责**: 构建和序列化数据集JSON文件

**接口**:
```python
class DatasetBuilder:
    def __init__(self):
        """初始化数据集构建器"""
        
    def add_order(self, order_data: OrderData, image_filename: str) -> None:
        """添加订单记录"""
        
    def save(self, output_path: Path) -> None:
        """保存数据集到JSON文件"""
        
    def to_dict(self) -> Dict:
        """转换为字典格式"""
```

### 6. ReceiptSynthesizer (主应用)

**职责**: 协调所有组件，执行完整的处理流程

**接口**:
```python
class ReceiptSynthesizer:
    def __init__(self, config: Config):
        """初始化合成器"""
        
    def run(self) -> ProcessingReport:
        """执行完整的合成流程"""
        
    def process_single_image(self, image_path: Path, order_id: str) -> bool:
        """处理单张图像"""
        
@dataclass
class Config:
    api_key: str
    source_dir: Path
    output_dir: Path
    recipe_file: Optional[Path]
    model_name: str
    
@dataclass
class ProcessingReport:
    total: int
    successful: int
    failed: int
    errors: List[Tuple[str, str]]  # (order_id, error_message)
```

## Data Models

### Dataset JSON Schema

```json
{
  "metadata": {
    "version": "1.0",
    "created_at": "2024-12-03T10:30:00Z",
    "total_orders": 100,
    "source": "receipt-image-synthesizer"
  },
  "orders": [
    {
      "order_id": "0001",
      "image_filename": "0001.png",
      "phone_number": "183****1234",
      "food_items": [
        {
          "name": "青椒肉丝",
          "price": 22
        },
        {
          "name": "米饭",
          "price": 2
        }
      ],
      "total_price": 24
    }
  ]
}
```

### 文件结构

```
project_root/
├── .env                          # API配置（不提交到git）
├── .env.example                  # 配置示例
├── src/
│   ├── recipe_prompt_generator.py  # 已有模块
│   └── receipt_synthesizer.py     # 主程序
├── original_data/                # 原始英文小票图像
│   ├── 000100.png
│   ├── 000101.png
│   └── ...
├── synthetic_data/               # 生成的输出（自动创建）
│   ├── 0001.png
│   ├── 0002.png
│   ├── ...
│   └── dataset.json
└── recipe_data/
    └── list.md                   # 菜品列表
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Image count consistency
*For any* execution of the system, if the original_data directory contains exactly 100 images, then the system should process all 100 images and generate exactly 100 order IDs from 0001 to 0100 in sequential order.
**Validates: Requirements 1.3**

### Property 2: Order ID uniqueness
*For any* set of generated orders, all order IDs should be unique and no order ID should appear more than once in the dataset.
**Validates: Requirements 1.3**

### Property 3: Prompt completeness
*For any* generated prompt, it should contain all four required fields: order number (订单), phone number (手机号), food list (餐品), and total price (总计).
**Validates: Requirements 2.3**

### Property 4: Dataset-image correspondence
*For any* order in the dataset.json file, the referenced image_filename should exist as a file in the synthetic_data directory.
**Validates: Requirements 4.2, 5.3**

### Property 5: Order data consistency
*For any* order in the dataset, the sum of all food_items prices should equal the total_price field.
**Validates: Requirements 5.1**

### Property 6: File naming format
*For any* saved synthetic image, the filename should match the pattern "\\d{4}\\.png" (four digits followed by .png extension).
**Validates: Requirements 4.2**

### Property 7: JSON structure validity
*For any* generated dataset.json file, it should be valid JSON and deserializable into the defined schema with metadata and orders arrays.
**Validates: Requirements 5.3**

### Property 8: Error isolation
*For any* single image processing failure, the system should continue processing remaining images and the final dataset should contain entries for all successfully processed orders.
**Validates: Requirements 8.1**

## Error Handling

### Error Categories

1. **Configuration Errors** (Fatal)
   - Missing API key
   - Invalid source directory
   - 处理方式: 立即终止，显示清晰错误消息

2. **Validation Errors** (Fatal)
   - 图像数量不等于100
   - 处理方式: 立即终止，显示期望值和实际值

3. **API Errors** (Recoverable)
   - 网络超时
   - Rate limiting
   - API返回错误
   - 处理方式: 指数退避重试（最多3次），失败后记录并继续

4. **File I/O Errors** (Recoverable)
   - 图像读取失败
   - 图像保存失败
   - 处理方式: 记录错误，跳过当前订单，继续处理

5. **Prompt Generation Errors** (Recoverable)
   - RecipePromptGenerator异常
   - 处理方式: 记录错误，跳过当前订单，继续处理

### Retry Strategy

```python
def exponential_backoff(attempt: int, base_delay: float = 1.0) -> float:
    """计算重试延迟: base_delay * (2 ^ attempt)"""
    return base_delay * (2 ** attempt)

# 示例: 1秒, 2秒, 4秒
```

### Logging Strategy

- 使用Python标准库`logging`模块
- 日志级别:
  - INFO: 进度更新、成功操作
  - WARNING: 可恢复错误、重试
  - ERROR: 不可恢复错误、跳过的订单
  - CRITICAL: 致命错误、程序终止
- 日志格式: `[时间] [级别] [订单号] 消息`

## Testing Strategy

### Unit Testing

使用`pytest`框架进行单元测试，覆盖以下组件：

1. **ImageLoader测试**
   - 测试图像扫描和排序
   - 测试数量验证（正常和异常情况）
   - 使用临时目录和mock文件

2. **PromptGenerator测试**
   - 测试prompt生成格式
   - 测试订单数据提取
   - 验证所有必需字段存在

3. **DatasetBuilder测试**
   - 测试订单添加
   - 测试JSON序列化
   - 验证schema结构

4. **GeminiClient测试**
   - Mock API调用
   - 测试重试逻辑
   - 测试错误处理

### Property-Based Testing

使用`hypothesis`库进行基于属性的测试：

**配置要求**:
- 每个property测试运行最少100次迭代
- 使用`@given`装饰器定义输入生成策略
- 每个测试必须标注对应的设计文档属性编号

**测试属性**:

1. **Property 1: Image count consistency**
   - 生成不同数量的mock图像文件
   - 验证系统正确处理100张图像的情况
   - 验证非100张图像时正确报错

2. **Property 2: Order ID uniqueness**
   - 生成随机数量的订单
   - 验证所有order_id唯一

3. **Property 5: Order data consistency**
   - 生成随机food_items列表
   - 验证total_price等于所有item价格之和

4. **Property 6: File naming format**
   - 生成随机order_id
   - 验证生成的文件名符合格式

5. **Property 7: JSON structure validity**
   - 生成随机订单数据
   - 验证序列化后的JSON可以反序列化
   - 验证schema完整性

### Integration Testing

端到端测试（使用mock Gemini API）：
- 准备小规模测试数据集（5-10张图像）
- Mock Gemini API响应
- 验证完整流程：扫描→生成→调用→保存→数据集
- 验证输出文件存在性和格式正确性

### Testing Framework Selection

- **Unit Testing**: `pytest` (Python标准测试框架)
- **Property-Based Testing**: `hypothesis` (Python PBT库)
- **Mocking**: `pytest-mock` 或 `unittest.mock`
- **Coverage**: `pytest-cov`

## Implementation Notes

### Dependencies

```
google-generativeai>=0.3.0  # Gemini API SDK
python-dotenv>=1.0.0        # 环境变量管理
Pillow>=10.0.0              # 图像处理
pytest>=7.4.0               # 测试框架
hypothesis>=6.90.0          # 属性测试
pytest-mock>=3.12.0         # Mock支持
```

### Environment Variables

```bash
# .env.example
GEMINI_API_KEY=your_api_key_here
MODEL_NAME=gemini-2.0-flash-exp  # 可选，默认值
SOURCE_DIR=original_data          # 可选，默认值
OUTPUT_DIR=synthetic_data         # 可选，默认值
```

### Command Line Interface

```bash
# 基本用法
python src/receipt_synthesizer.py

# 带参数
python src/receipt_synthesizer.py --source original_data --output synthetic_data

# 显示帮助
python src/receipt_synthesizer.py --help
```

### Progress Display

```
Receipt Image Synthesizer v1.0
==============================

Scanning images... Found 100 images ✓
Initializing Gemini API... ✓

Processing images:
[################------------------] 45/100 (45%) - Order 0045
  ✓ 0001: Generated successfully
  ✓ 0002: Generated successfully
  ...
  ✗ 0023: API error - retrying...
  ✓ 0023: Generated successfully (retry 1)
  ...

Generating dataset.json... ✓

Summary:
========
Total: 100
Successful: 98
Failed: 2

Failed orders:
- 0067: Network timeout after 3 retries
- 0089: Invalid image format

Output saved to: synthetic_data/
```

### Performance Considerations

- **API Rate Limiting**: Gemini API有请求频率限制，需要实现适当的延迟
- **并发处理**: 初始版本使用顺序处理，未来可考虑异步并发（使用`asyncio`）
- **内存管理**: 逐个处理图像，避免同时加载所有图像到内存
- **估计处理时间**: 假设每张图像API调用需要2-5秒，总计约3-8分钟

### Security Considerations

- API密钥通过环境变量管理，不硬编码
- .env文件应添加到.gitignore
- 提供.env.example作为配置模板
- 不在日志中记录完整API密钥（仅显示前4位）
