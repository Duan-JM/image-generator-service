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
├── test_image_enhancement.sh   # 图像增强测试脚本
├── create_test_image.py        # 创建测试图像的脚本
├── sample_image.png            # 示例图像（64x64 像素）
├── sample_image_base64.txt     # Base64 编码的示例图像
└── demo_output/                # 输出目录（运行时创建）
    ├── service.log             # 服务日志
    ├── enhancement_response.json # 增强响应结果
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

# 运行主演示脚本
./demo.sh
```

演示脚本将自动：
- 检查依赖环境
- 安装 Python 包
- 启动图像增强服务
- 执行健康检查
- 测试基本 API 功能
- 提供手动测试说明

### 2. 运行图像增强测试

在服务启动后，你可以运行专门的图像增强测试：

```bash
# 在另一个终端中运行（服务需要保持运行状态）
./test_image_enhancement.sh
```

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

## 使用真实图像测试

要使用真实图像进行测试，你需要：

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