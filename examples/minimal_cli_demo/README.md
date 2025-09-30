# Image Enhancement Service - Minimal CLI Demo

这是一个图像增强服务的最小命令行演示案例，展示了如何使用 CLI 接口启动服务并进行基本的图像超分辨率操作。

## 功能概述

- 🎨 **图像超分辨率**: 使用 SwinIR/Swin2SR 模型提升图像分辨率
- 🚀 **轻量级配置**: 使用轻量级模型适合演示和开发
- 💾 **本地存储**: 将处理后的图像保存到本地目录
- 🔧 **CLI 接口**: 通过命令行参数配置服务

## 文件结构

```
examples/minimal_cli_demo/
├── README.md                    # 本说明文档
├── env.example                  # 环境配置文件
├── demo.sh                     # 主演示脚本
├── url_demo.sh                 # URL图像增强演示脚本
├── sample_image.png            # 示例图像（64x64 像素）
├── sample_image_base64.txt     # Base64 编码的示例图像
└── demo_output/                # 输出目录（运行时创建）
    ├── service.log             # 服务日志
    ├── enhancement_response.json # 增强响应结果
    ├── url_enhancement_response.json # URL增强响应结果
    └── enhanced_images/        # 增强后的图像
```

## 环境要求

- Python 3.9+
- Poetry (依赖管理)
- curl (用于 HTTP 请求测试)

## 快速开始

### 1. 运行演示脚本

```bash
# 进入演示目录
cd examples/minimal_cli_demo

# 运行主演示脚本（包含Base64和URL测试）
./demo.sh
```

演示脚本将自动：
- 检查依赖环境
- 安装 Python 包
- 启动图像增强服务
- 执行健康检查
- 测试 Base64 图像增强
- 测试 URL 图像增强
- 提供手动测试说明

### 2. 运行 URL 图像增强专项演示

如果你想专门测试 URL 图像功能：

```bash
# 运行 URL 专项演示（包含多种在线图像源测试）
./url_demo.sh
```

URL 演示脚本包含：
- 多种在线图像源测试（Lorem Picsum、Placeholder 等）
- 混合输入测试（URL + Base64）
- 详细的手动测试说明
- 错误处理演示

### 3. 手动启动服务

如果你想手动控制服务，可以使用以下步骤：

```bash
# 返回项目根目录
cd ../../

# 使用环境配置启动服务
source examples/minimal_cli_demo/env.example

# 启动服务
poetry run python -m image_generator_service.cli \
    --host $IMG_GEN_HOST \
    --port $IMG_GEN_PORT \
    --model $IMG_GEN_MODEL_NAME \
    --device $IMG_GEN_DEVICE \
    --local-save-path ./examples/minimal_cli_demo/demo_output \
    --dev
```

## API 使用示例

### 健康检查

```bash
curl http://localhost:8000/health
```

### 列出可用模型

```bash
curl http://localhost:8000/models
```

### 图像增强

#### 使用 Base64 格式

```bash
curl -X POST http://localhost:8000/enhance \
  -H "Content-Type: application/json" \
  -d '{
    "images": ["data:image/png;base64,<base64编码的图像数据>"],
    "generation_options": {
      "format": "png"
    },
    "upload_options": {
      "auto_upload": true,
      "provider": "local"
    }
  }'
```

#### 使用图像 URL

```bash
curl -X POST http://localhost:8000/enhance \
  -H "Content-Type: application/json" \
  -d '{
    "images": ["https://picsum.photos/100/100"],
    "generation_options": {
      "format": "png"
    },
    "upload_options": {
      "auto_upload": true,
      "provider": "local"
    }
  }'
```

#### 混合输入（URL + Base64）

```bash
curl -X POST http://localhost:8000/enhance \
  -H "Content-Type: application/json" \
  -d '{
    "images": [
      "https://picsum.photos/64/64",
      "data:image/png;base64,<base64编码的图像数据>"
    ],
    "generation_options": {
      "format": "png"
    },
    "upload_options": {
      "auto_upload": true,
      "provider": "local"
    }
  }'
```

## 配置说明

环境配置文件 `env.example` 包含以下关键设置：

### 服务配置
- `IMG_GEN_HOST`: 服务绑定地址 (默认: 0.0.0.0)
- `IMG_GEN_PORT`: 服务端口 (默认: 8000)
- `IMG_GEN_DEBUG`: 调试模式 (默认: true)

### 模型配置
- `IMG_GEN_MODEL_NAME`: 使用的模型名称 (默认: caidas/swin2SR-lightweight-x2-64)
- `IMG_GEN_DEVICE`: 推理设备 (auto/cpu/cuda/mps)
- `IMG_GEN_MODEL_CACHE_DIR`: 模型缓存目录

### 图像处理配置
- `IMG_GEN_DEFAULT_WIDTH/HEIGHT`: 默认图像尺寸 (256x256)
- `IMG_GEN_MAX_WIDTH/HEIGHT`: 最大图像尺寸 (512x512)
- `IMG_GEN_LOCAL_SAVE_PATH`: 本地保存路径

## URL 图像支持功能

### 支持的 URL 格式

服务现在支持直接使用图像 URL 作为输入：

- ✅ **HTTP/HTTPS URLs**: 支持标准的 HTTP 和 HTTPS 协议
- ✅ **图像格式**: PNG, JPEG, WebP, BMP, TIFF
- ✅ **混合输入**: 可以同时使用 URL 和 Base64 格式
- ✅ **自动验证**: URL 格式和图像内容验证
- ✅ **错误处理**: 详细的错误信息和状态码
- ✅ **超时保护**: 防止长时间等待
- ✅ **大小限制**: 自动检查图像大小限制

### URL 使用示例

#### 基本 URL 使用

```bash
# 使用在线图像 URL
curl -X POST http://localhost:8000/enhance \
  -H "Content-Type: application/json" \
  -d '{
    "images": ["https://picsum.photos/200/200"],
    "generation_options": {"format": "png"},
    "upload_options": {"auto_upload": true, "provider": "local"}
  }'
```

#### 多个 URL

```bash
# 批量处理多个 URL
curl -X POST http://localhost:8000/enhance \
  -H "Content-Type: application/json" \
  -d '{
    "images": [
      "https://picsum.photos/100/100?random=1",
      "https://picsum.photos/100/100?random=2",
      "https://via.placeholder.com/150x150.png"
    ],
    "generation_options": {"format": "png"},
    "upload_options": {"auto_upload": true, "provider": "local"}
  }'
```

#### URL 和 Base64 混合

```bash
# 混合使用 URL 和 Base64
curl -X POST http://localhost:8000/enhance \
  -H "Content-Type: application/json" \
  -d '{
    "images": [
      "https://picsum.photos/64/64",
      "data:image/png;base64,'$(cat sample_image_base64.txt)'"
    ],
    "generation_options": {"format": "png"},
    "upload_options": {"auto_upload": true, "provider": "local"}
  }'
```

### 推荐的测试 URL 源

1. **Lorem Picsum**: `https://picsum.photos/{width}/{height}`
   - 提供随机高质量图像
   - 支持各种尺寸参数

2. **Via Placeholder**: `https://via.placeholder.com/{width}x{height}`
   - 提供简单的占位符图像
   - 可自定义颜色和文字

3. **HTTPBin**: `https://httpbin.org/image/{format}`
   - 提供测试用图像
   - 支持多种格式

## 使用真实图像测试

### 方法一：使用 URL（推荐）

直接使用在线图像 URL，无需下载和转换：

```bash
# 直接使用在线图像
curl -X POST http://localhost:8000/enhance \
  -H "Content-Type: application/json" \
  -d '{
    "images": ["https://your-image-url.com/image.jpg"],
    "generation_options": {"format": "png"},
    "upload_options": {"auto_upload": true, "provider": "local"}
  }'
```

### 方法二：使用 Base64

要使用本地图像文件进行测试：

1. **准备图像文件**:
   ```bash
   # 将图像转换为 base64
   base64 -i your_image.png > image_base64.txt
   ```

2. **构建请求**:
   ```bash
   # 创建请求 JSON
   cat > test_request.json << EOF
   {
     "images": ["data:image/png;base64,$(cat image_base64.txt)"],
     "generation_options": {
       "format": "png"
     },
     "upload_options": {
       "auto_upload": true,
       "provider": "local"
     }
   }
   EOF
   ```

3. **发送请求**:
   ```bash
   curl -X POST http://localhost:8000/enhance \
     -H "Content-Type: application/json" \
     -d @test_request.json
   ```

## 故障排除

### 常见问题

1. **Poetry 未安装**:
   ```bash
   curl -sSL https://install.python-poetry.org | python3 -
   ```

2. **依赖安装失败**:
   ```bash
   poetry install --verbose
   ```

3. **服务启动失败**:
   - 检查端口是否被占用
   - 查看日志文件: `demo_output/service.log`
   - 确保模型下载完成

4. **内存不足**:
   - 使用 CPU 模式: 设置 `IMG_GEN_DEVICE=cpu`
   - 减小批处理大小: 设置 `IMG_GEN_MAX_BATCH_SIZE=1`

### 日志查看

```bash
# 查看服务日志
tail -f examples/minimal_cli_demo/demo_output/service.log

# 查看实时日志
poetry run python -m image_generator_service.cli --dev --log-level DEBUG
```

## 下一步

- 尝试不同的模型配置
- 测试不同尺寸的图像
- 探索其他 API 端点
- 配置云存储提供商
- 集成到你的应用程序中

## 支持

如果遇到问题，请：
1. 查看服务日志
2. 检查环境配置
3. 验证依赖安装
4. 参考主项目文档