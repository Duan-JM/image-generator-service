# Base64 返回功能说明

## 概述

该功能允许服务直接在响应中返回 base64 编码的增强图片，而不需要保存到本地磁盘或上传到云存储。这样可以：

✅ **避免磁盘空间浪费** - 不会在本地累积临时文件
✅ **提高响应速度** - 无需文件 I/O 操作
✅ **简化使用** - 直接在响应中获取图片数据
✅ **保持隐私** - 图片不会被保存或上传到任何地方

## 使用方法

### 1. 请求参数

在 `upload_options` 中设置 `return_base64: true`：

```json
{
  "images": [
    "data:image/png;base64,iVBORw0KGgoAAAANS...",
    "https://example.com/image.jpg"
  ],
  "generation_options": {
    "format": "png"
  },
  "upload_options": {
    "auto_upload": false,
    "return_base64": true
  }
}
```

### 2. 响应格式

服务将返回包含 base64 数据的响应：

```json
{
  "enhanced_images": [
    {
      "image_id": "img_123456_1",
      "url": null,
      "local_path": null,
      "base64_data": "data:image/png;base64,iVBORw0KGgoAAAANS...",
      "width": 512,
      "height": 512,
      "format": "png",
      "size_bytes": 245760,
      "created_at": "2025-09-30T12:00:00Z"
    }
  ],
  "processing_time_ms": 1234.5,
  "model_info": {
    "model_name": "caidas/swin2SR-lightweight-x2-64",
    "device": "cpu"
  },
  "request_id": "req_123456"
}
```

### 3. 使用示例

#### cURL 示例

```bash
# 使用 base64 输入并返回 base64 输出
curl -X POST http://localhost:8000/enhance \
  -H "Content-Type: application/json" \
  -d '{
    "images": ["data:image/png;base64,iVBORw0KGgoAAAANS..."],
    "generation_options": {
      "format": "png"
    },
    "upload_options": {
      "auto_upload": false,
      "return_base64": true
    }
  }'
```

#### Python 示例

```python
import requests
import base64
from PIL import Image
from io import BytesIO

# 读取本地图片并转换为 base64
with open("input.png", "rb") as f:
    img_data = base64.b64encode(f.read()).decode("utf-8")
    base64_input = f"data:image/png;base64,{img_data}"

# 发送增强请求
response = requests.post(
    "http://localhost:8000/enhance",
    json={
        "images": [base64_input],
        "generation_options": {"format": "png"},
        "upload_options": {
            "auto_upload": False,
            "return_base64": True
        }
    }
)

# 解析响应并保存增强后的图片
result = response.json()
for img in result["enhanced_images"]:
    # 从 base64 数据中提取图片
    base64_data = img["base64_data"]
    # 移除 "data:image/png;base64," 前缀
    img_data = base64_data.split(",", 1)[1]
    img_bytes = base64.b64decode(img_data)
    
    # 保存或处理图片
    image = Image.open(BytesIO(img_bytes))
    image.save(f"enhanced_{img['image_id']}.png")
    print(f"保存增强图片: {img['image_id']}")
```

#### JavaScript/TypeScript 示例

```typescript
// 读取文件并转换为 base64
async function enhanceImage(file: File): Promise<string> {
  const reader = new FileReader();
  
  const base64 = await new Promise<string>((resolve) => {
    reader.onload = () => {
      const result = reader.result as string;
      resolve(result);
    };
    reader.readAsDataURL(file);
  });

  // 发送增强请求
  const response = await fetch('http://localhost:8000/enhance', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      images: [base64],
      generation_options: { format: 'png' },
      upload_options: {
        auto_upload: false,
        return_base64: true,
      },
    }),
  });

  const result = await response.json();
  
  // 返回增强后的 base64 图片
  return result.enhanced_images[0].base64_data;
}

// 在浏览器中显示增强后的图片
enhanceImage(inputFile).then(base64Data => {
  const img = document.createElement('img');
  img.src = base64Data;
  document.body.appendChild(img);
});
```

## 不同使用模式对比

### 模式 1: 返回 Base64（推荐 - 不保存到磁盘）

```json
{
  "upload_options": {
    "auto_upload": false,
    "return_base64": true
  }
}
```

**特点:**
- ✅ 不会保存任何文件到磁盘
- ✅ 直接在响应中获取图片数据
- ✅ 最快的响应速度
- ⚠️ 响应体积较大（base64 编码约增加 33% 体积）

### 模式 2: 上传到云存储（获取 URL）

```json
{
  "upload_options": {
    "auto_upload": true,
    "provider": "imgur",
    "return_base64": false
  }
}
```

**特点:**
- ✅ 获取可公开访问的 URL
- ✅ 响应体积小
- ⚠️ 需要配置云存储服务
- ⚠️ 可能会在本地保留备份文件

### 模式 3: 保存到本地磁盘

```json
{
  "upload_options": {
    "auto_upload": false,
    "provider": "local",
    "return_base64": false
  }
}
```

**特点:**
- ✅ 文件保存在服务器本地
- ✅ 可通过 local_path 访问
- ⚠️ 会在磁盘上累积文件，需要定期清理

### 模式 4: 最小化返回（不推荐）

```json
{
  "upload_options": {
    "auto_upload": false,
    "return_base64": false
  }
}
```

**特点:**
- ⚠️ 只返回图片元数据（宽高、格式等）
- ⚠️ 无法获取实际图片内容
- ❌ 增强后的图片数据被丢弃

## 性能考虑

### Base64 编码开销

- Base64 编码会增加约 33% 的数据大小
- 编码过程开销很小（< 10ms 对于典型的图片）
- 不涉及磁盘 I/O，整体性能更好

### 推荐使用场景

**适合使用 base64 返回:**
- 实时图片增强应用
- 临时性图片处理
- 不需要持久化存储的场景
- 移动应用或前端直接显示

**适合使用云存储 URL:**
- 需要长期保存图片
- 需要分享给其他用户
- 图片文件较大（> 5MB）
- 需要 CDN 加速

## 注意事项

1. **响应大小限制**: 某些 HTTP 客户端或代理可能对响应大小有限制，建议 base64 响应不超过 10MB
2. **内存使用**: base64 编码在内存中完成，处理大量或大尺寸图片时注意内存使用
3. **兼容性**: 所有现代浏览器和 HTTP 客户端都支持 base64 数据 URL
4. **安全性**: base64 数据不会被保存到磁盘，但会在网络传输中可见（建议使用 HTTPS）

## 故障排除

### Q: 为什么响应中的 base64_data 是 null？

A: 检查请求中是否正确设置了 `"return_base64": true`

### Q: 如何在浏览器中直接显示 base64 图片？

A: 直接将 base64_data 设置为 img 标签的 src 属性：
```html
<img src="data:image/png;base64,iVBORw0..." />
```

### Q: Base64 数据太大怎么办？

A: 考虑使用云存储模式获取 URL，或者降低图片质量/尺寸

## 版本历史

- **v1.1.0** (2025-09-30): 添加 `return_base64` 选项，支持在响应中直接返回 base64 图片数据
- **v1.0.0**: 初始版本，仅支持文件保存和云存储上传
