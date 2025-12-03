# Requirements Document

## Introduction

本系统是一个基于Google Gemini API的小票图像合成工具，用于将英文小票图像转换为中文小票图像，生成AI训练和测试所需的合成数据集。系统读取原始英文小票图像，使用RecipePromptGenerator生成中文订单信息，调用Gemini的图像编辑功能生成包含中文内容的新图像，并输出结构化的数据集文件。

## Glossary

- **System**: 小票图像合成系统（Receipt Image Synthesizer）
- **Original Image**: 位于original_data目录中的英文小票图像文件
- **Synthetic Image**: 系统生成的包含中文订单信息的新小票图像
- **Order ID**: 订单标识符，格式为0001到0100的四位数字
- **RecipePromptGenerator**: 已有的Python模块，用于生成随机中文订单信息的prompt
- **Gemini API**: Google的生成式AI API，用于图像编辑功能
- **Dataset JSON**: 记录订单数据和图像文件关联关系的JSON格式文件
- **Prompt**: 发送给Gemini API的指令文本，包含订单号、手机号、餐品列表和总价

## Requirements

### Requirement 1

**User Story:** 作为开发者，我希望系统能够读取original_data目录中的所有原始图像，以便为每张图像生成对应的合成数据。

#### Acceptance Criteria

1. WHEN the System starts THEN the System SHALL scan the original_data directory and identify all PNG image files
2. WHEN scanning the directory THEN the System SHALL sort the image files by filename in ascending order
3. WHEN 100 image files are found THEN the System SHALL map each image to an Order ID from 0001 to 0100 sequentially
4. IF the number of images is not equal to 100 THEN the System SHALL report an error and terminate execution

### Requirement 2

**User Story:** 作为开发者，我希望系统能够为每个订单生成中文prompt，以便指导Gemini API生成正确的中文小票内容。

#### Acceptance Criteria

1. WHEN processing each Original Image THEN the System SHALL invoke RecipePromptGenerator with the corresponding Order ID
2. WHEN RecipePromptGenerator is invoked THEN the System SHALL receive a Prompt containing order number, phone number, food list, and total price in Chinese
3. WHEN the Prompt is generated THEN the System SHALL validate that the Prompt contains all required fields (订单号、手机号、餐品、总计)
4. IF RecipePromptGenerator fails THEN the System SHALL log the error and continue with the next image

### Requirement 3

**User Story:** 作为开发者，我希望系统能够调用Gemini API处理图像，以便将英文小票转换为中文小票。

#### Acceptance Criteria

1. WHEN the System has an Original Image and Prompt THEN the System SHALL upload the image to Gemini API
2. WHEN uploading the image THEN the System SHALL send the Prompt along with the image to the Gemini API image editing endpoint
3. WHEN the API responds THEN the System SHALL receive the Synthetic Image data
4. IF the API call fails THEN the System SHALL retry up to 3 times with exponential backoff
5. IF all retries fail THEN the System SHALL log the error and continue with the next image

### Requirement 4

**User Story:** 作为开发者，我希望系统能够保存生成的图像并按订单号命名，以便后续使用和管理。

#### Acceptance Criteria

1. WHEN a Synthetic Image is received from Gemini API THEN the System SHALL save it to the synthetic_data directory
2. WHEN saving the image THEN the System SHALL name the file using the format "{Order ID}.png" (e.g., "0001.png")
3. WHEN the synthetic_data directory does not exist THEN the System SHALL create it before saving files
4. IF a file with the same name already exists THEN the System SHALL overwrite it
5. WHEN the image is saved THEN the System SHALL verify the file was written successfully

### Requirement 5

**User Story:** 作为开发者，我希望系统能够生成结构化的数据集JSON文件，以便记录每个订单的详细信息和对应的图像文件。

#### Acceptance Criteria

1. WHEN processing each order THEN the System SHALL extract structured data from the Prompt including order_id, phone_number, food_items (with names and prices), and total_price
2. WHEN all images are processed THEN the System SHALL create a Dataset JSON file at synthetic_data/dataset.json
3. WHEN creating the Dataset JSON THEN the System SHALL format it as an array of order objects with fields: order_id, image_filename, phone_number, food_items (array of {name, price}), and total_price
4. WHEN writing the JSON file THEN the System SHALL use UTF-8 encoding and pretty-print formatting with 2-space indentation
5. IF the JSON file already exists THEN the System SHALL overwrite it with the new data

### Requirement 6

**User Story:** 作为开发者，我希望系统能够从环境变量读取API配置，以便安全地管理API密钥。

#### Acceptance Criteria

1. WHEN the System starts THEN the System SHALL load configuration from a .env file in the project root
2. WHEN loading configuration THEN the System SHALL read the GEMINI_API_KEY environment variable
3. IF the .env file does not exist THEN the System SHALL check for the environment variable in the system environment
4. IF GEMINI_API_KEY is not found THEN the System SHALL report an error and terminate execution
5. WHEN the System is distributed THEN the System SHALL include a .env.example file with placeholder values

### Requirement 7

**User Story:** 作为开发者，我希望系统提供清晰的命令行界面，以便方便地运行和监控图像合成过程。

#### Acceptance Criteria

1. WHEN the System is invoked from command line THEN the System SHALL display a startup message with the program name and version
2. WHEN processing each image THEN the System SHALL display progress information including current Order ID and completion percentage
3. WHEN an error occurs THEN the System SHALL display a clear error message with the Order ID and error details
4. WHEN processing completes THEN the System SHALL display a summary including total images processed, successful count, and failed count
5. WHEN the System runs THEN the System SHALL provide real-time progress updates without requiring verbose flags

### Requirement 8

**User Story:** 作为开发者，我希望系统能够优雅地处理错误，以便在部分失败时仍能完成其他订单的处理。

#### Acceptance Criteria

1. WHEN an error occurs during processing of one order THEN the System SHALL log the error and continue processing remaining orders
2. WHEN API rate limits are encountered THEN the System SHALL wait and retry with appropriate backoff
3. WHEN network errors occur THEN the System SHALL retry the failed request up to 3 times
4. WHEN file I/O errors occur THEN the System SHALL log the error with file path and error details
5. WHEN processing completes THEN the System SHALL generate a summary report of all errors encountered
