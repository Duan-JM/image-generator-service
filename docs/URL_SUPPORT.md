# URL图片支持功能 - 更新说明

## 🆕 新增功能

Image Generator Service 现在支持从HTTP/HTTPS URL直接下载并处理图片，无需预先下载到本地或转换为base64格式。

### 主要特性

- ✅ **URL图片支持**: 直接使用HTTP/HTTPS URL作为图片输入
- ✅ **混合输入**: 同一请求中可以混合使用URL和base64格式
- ✅ **安全验证**: URL格式验证、文件大小限制、内容类型检查
- ✅ **错误处理**: 详细的错误信息和状态码
- ✅ **性能优化**: 异步下载、超时控制

## 📋 支持的图片格式

- JPEG/JPG
- PNG
- WebP
- GIF
- BMP
- TIFF

## 🔧 配置参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| 最大文件大小 | 10MB | 基于配置中的 `MAX_IMAGE_SIZE_MB` |
| 下载超时 | 30秒 | HTTP请求超时时间 |
| 支持协议 | HTTP, HTTPS | 只支持这两种协议 |

## 📝 API使用示例

### 1. 纯URL格式

```json
{
  "images": [
    "https://example.com/image1.jpg",
    "https://example.com/image2.png"
  ],
  "generation_options": {
    "format": "png"
  },
  "upload_options": {
    "auto_upload": true,
    "provider": "imgur"
  }
}
```

### 2. 纯Base64格式（保持向后兼容）

```json
{
  "images": [
    "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQEAAA...",
    "data:image/png;base64,iVBORw0KGgoAAAANSUhEUg..."
  ],
  "generation_options": {
    "format": "jpeg"
  }
}
```

### 3. 混合格式

```json
{
  "images": [
    "https://example.com/remote-image.jpg",
    "data:image/png;base64,iVBORw0KGgoAAAANSUhEUg..."
  ],
  "generation_options": {
    "format": "png"
  }
}
```

## 🚨 错误处理

### URLDownloadError

当URL图片下载失败时抛出，包含以下错误代码：

- `HTTP_ERROR`: HTTP状态码不是200
- `UNSUPPORTED_CONTENT_TYPE`: 不支持的图片格式
- `FILE_TOO_LARGE`: 文件超过大小限制
- `NETWORK_ERROR`: 网络连接错误
- `DOWNLOAD_TIMEOUT`: 下载超时
- `INVALID_URL_SCHEME`: 不支持的URL协议
- `INVALID_URL_HOSTNAME`: 无效的主机名

### ValidationError

输入验证失败时抛出：

- `INVALID_IMAGE_FORMAT`: 图片格式不正确
- `IMAGE_PROCESSING_ERROR`: 图片处理失败

## 🔍 实现细节

### 新增文件

1. **`src/image_generator_service/utils/image_downloader.py`**
   - `ImageDownloader` 类：负责URL图片下载
   - URL验证、HTTP客户端管理、错误处理

2. **异常类更新**
   - `URLDownloadError`: URL下载相关错误

### 修改文件

1. **`src/image_generator_service/schemas.py`**
   - 更新 `ImageEnhancementRequest` 支持URL输入
   - 增强输入验证逻辑

2. **`src/image_generator_service/app.py`**
   - 集成 `ImageDownloader`
   - 更新 `/enhance` 端点支持URL和base64混合输入
   - 添加URL下载错误处理

## 🧪 测试

运行示例测试：

```bash
python examples/url_image_demo.py
```

## 📊 性能考虑

- **并发下载**: 使用httpx异步客户端
- **内存管理**: 流式下载大文件，避免内存溢出
- **超时控制**: 防止长时间等待
- **文件大小检查**: 避免下载过大文件

## 🔄 向后兼容性

- ✅ 完全向后兼容现有的base64格式输入
- ✅ API接口保持不变
- ✅ 现有功能不受影响

## 📈 使用建议

1. **URL格式推荐**: 对于大文件使用URL，减少请求体大小
2. **混合使用**: 根据图片来源灵活选择输入格式
3. **错误处理**: 实现适当的重试机制处理网络错误
4. **安全考虑**: 验证URL来源，避免访问内网地址

## 🐛 已知限制

- 只支持HTTP/HTTPS协议
- 不支持需要认证的URL
- 文件大小受配置限制
- 下载超时固定为30秒