#!/usr/bin/env python3
"""
下载 Hugging Face 模型到本地目录
用于离线部署

使用方法:
    python3 download_models.py

功能:
    - 下载指定的 Hugging Face 模型到本地
    - 支持多个模型批量下载
    - 显示下载进度和状态
    - 验证下载完整性
"""

import os
import sys

try:
    import torch
    from transformers import AutoImageProcessor, AutoModelForImageToImage
except ImportError:
    print("❌ 错误: 缺少必要的依赖")
    print("\n请先安装依赖:")
    print("  pip install transformers torch pillow")
    sys.exit(1)


def download_model(model_name: str, cache_dir: str = "./models") -> bool:
    """
    下载指定的模型到本地缓存目录

    Args:
        model_name: 模型名称（HuggingFace model ID）
        cache_dir: 缓存目录路径

    Returns:
        bool: 下载是否成功
    """
    print(f"\n{'='*70}")
    print(f"📥 正在下载模型: {model_name}")
    print(f"📁 保存位置: {os.path.abspath(cache_dir)}")
    print(f"{'='*70}\n")

    try:
        # 下载图像处理器
        print("1️⃣ 下载图像处理器...")
        processor = AutoImageProcessor.from_pretrained(
            model_name,
            cache_dir=cache_dir,
            resume_download=True,
        )
        print("   ✅ 图像处理器下载完成")

        # 下载模型
        print("\n2️⃣ 下载模型权重...")
        print("   ⏳ 这可能需要几分钟，请耐心等待...")
        model = AutoModelForImageToImage.from_pretrained(
            model_name,
            cache_dir=cache_dir,
            resume_download=True,
            low_cpu_mem_usage=True,
        )
        print("   ✅ 模型权重下载完成")

        # 验证模型
        print("\n3️⃣ 验证模型完整性...")
        model_size = sum(p.numel() for p in model.parameters()) / 1_000_000
        print(f"   ✅ 模型参数量: {model_size:.2f}M")

        # 清理内存
        del processor
        del model
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

        print(f"\n{'='*70}")
        print(f"✅ 模型下载成功: {model_name}")
        print(f"{'='*70}")
        return True

    except Exception as e:
        print(f"\n{'='*70}")
        print(f"❌ 下载失败: {model_name}")
        print(f"错误信息: {str(e)}")
        print(f"{'='*70}")
        return False


def main():
    """主函数"""
    print("╔════════════════════════════════════════════════════════════════════╗")
    print("║     Hugging Face 模型下载工具 - 离线部署准备                        ║")
    print("╚════════════════════════════════════════════════════════════════════╝")

    # 配置
    cache_dir = "./models"

    # 创建缓存目录
    os.makedirs(cache_dir, exist_ok=True)
    print(f"\n📂 缓存目录: {os.path.abspath(cache_dir)}")

    # 要下载的模型列表
    models_to_download = [
        {
            "name": "caidas/swin2SR-lightweight-x2-64",
            "description": "轻量级 2x 超分辨率模型（默认，推荐）",
            "size": "~4 MB",
            "priority": "high",
        },
        # 可选模型（取消注释以下载）
        # {
        #     "name": "caidas/swin2SR-lightweight-x4-64",
        #     "description": "轻量级 4x 超分辨率模型",
        #     "size": "~4 MB",
        #     "priority": "medium"
        # },
        # {
        #     "name": "caidas/swin2SR-realworld-sr-x4-64-bsrgan-psnr",
        #     "description": "真实场景 4x 超分辨率模型",
        #     "size": "~10 MB",
        #     "priority": "low"
        # },
    ]

    # 显示将要下载的模型
    print(f"\n📋 将下载 {len(models_to_download)} 个模型:")
    for i, model_info in enumerate(models_to_download, 1):
        print(f"\n  {i}. {model_info['name']}")
        print(f"     - 描述: {model_info['description']}")
        print(f"     - 大小: {model_info['size']}")
        print(f"     - 优先级: {model_info['priority']}")

    # 确认下载
    print("\n" + "=" * 70)
    response = input("是否开始下载？[Y/n]: ").strip().lower()
    if response and response != "y":
        print("❌ 下载已取消")
        sys.exit(0)

    # 开始下载
    success_count = 0
    failed_count = 0

    for i, model_info in enumerate(models_to_download, 1):
        print(f"\n\n[{i}/{len(models_to_download)}] 处理模型...")

        if download_model(model_info["name"], cache_dir):
            success_count += 1
        else:
            failed_count += 1

    # 显示汇总
    print("\n\n" + "=" * 70)
    print("📊 下载汇总")
    print("=" * 70)
    print(f"✅ 成功: {success_count} 个模型")
    print(f"❌ 失败: {failed_count} 个模型")
    print(f"📁 模型位置: {os.path.abspath(cache_dir)}")

    # 显示目录大小
    try:
        import subprocess

        result = subprocess.run(["du", "-sh", cache_dir], capture_output=True, text=True)
        if result.returncode == 0:
            size = result.stdout.split()[0]
            print(f"💾 总大小: {size}")
    except:
        pass

    print("=" * 70)

    # 下一步说明
    if success_count > 0:
        print("\n✅ 下载完成！")
        print("\n📝 下一步操作:")
        print("  1. 压缩模型目录:")
        print(f"     tar -czf models.tar.gz models/")
        print("\n  2. 传输到离线环境:")
        print("     scp models.tar.gz user@offline-server:/path/to/project/")
        print("\n  3. 在离线环境解压:")
        print("     tar -xzf models.tar.gz")
        print("\n  4. 启动服务:")
        print("     docker-compose up -d")
        print("\n📖 详细说明请查看: docs/OFFLINE_DEPLOYMENT.md")
    else:
        print("\n❌ 所有模型下载失败，请检查:")
        print("  - 网络连接是否正常")
        print("  - 是否有足够的磁盘空间")
        print("  - 依赖是否正确安装")
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n❌ 用户中断下载")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ 发生错误: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)
