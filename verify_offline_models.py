#!/usr/bin/env python3
"""
验证本地模型是否可以离线加载

使用方法:
    python3 verify_offline_models.py

功能:
    - 检查模型目录结构
    - 验证模型文件完整性
    - 测试离线加载模型
    - 生成验证报告
"""

import os
import sys
from pathlib import Path


def check_model_directory(cache_dir: str = "./models") -> dict:
    """
    检查模型目录结构

    Args:
        cache_dir: 模型缓存目录

    Returns:
        dict: 检查结果
    """
    results = {
        "exists": False,
        "models_found": [],
        "total_size": 0,
        "files_count": 0,
    }

    cache_path = Path(cache_dir)

    if not cache_path.exists():
        return results

    results["exists"] = True

    # 查找模型目录
    for model_dir in cache_path.glob("models--*"):
        if model_dir.is_dir():
            model_name = model_dir.name.replace("models--", "").replace("--", "/")

            # 检查必要的文件
            snapshots_dir = model_dir / "snapshots"
            blobs_dir = model_dir / "blobs"
            refs_dir = model_dir / "refs"

            model_info = {
                "name": model_name,
                "path": str(model_dir),
                "has_snapshots": snapshots_dir.exists(),
                "has_blobs": blobs_dir.exists(),
                "has_refs": refs_dir.exists(),
                "files": [],
                "size": 0,
            }

            # 统计文件
            if snapshots_dir.exists():
                for snapshot in snapshots_dir.glob("*"):
                    if snapshot.is_dir():
                        for file in snapshot.rglob("*"):
                            if file.is_file():
                                model_info["files"].append(file.name)
                                model_info["size"] += file.stat().st_size

            if blobs_dir.exists():
                for blob in blobs_dir.rglob("*"):
                    if blob.is_file():
                        model_info["size"] += blob.stat().st_size

            results["models_found"].append(model_info)
            results["total_size"] += model_info["size"]
            results["files_count"] += len(model_info["files"])

    return results


def test_offline_loading(model_name: str, cache_dir: str = "./models") -> dict:
    """
    测试离线加载模型

    Args:
        model_name: 模型名称
        cache_dir: 缓存目录

    Returns:
        dict: 测试结果
    """
    result = {
        "success": False,
        "error": None,
        "processor_loaded": False,
        "model_loaded": False,
        "model_size": 0,
    }

    try:
        # 设置离线模式
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["TRANSFORMERS_OFFLINE"] = "1"

        import torch
        from transformers import AutoImageProcessor, AutoModelForImageToImage

        print(f"   ⏳ 正在加载处理器...")
        processor = AutoImageProcessor.from_pretrained(
            model_name,
            cache_dir=cache_dir,
            local_files_only=True,  # 强制只使用本地文件
        )
        result["processor_loaded"] = True
        print(f"   ✅ 处理器加载成功")

        print(f"   ⏳ 正在加载模型...")
        model = AutoModelForImageToImage.from_pretrained(
            model_name,
            cache_dir=cache_dir,
            local_files_only=True,  # 强制只使用本地文件
            low_cpu_mem_usage=True,
        )
        result["model_loaded"] = True
        print(f"   ✅ 模型加载成功")

        # 计算模型大小
        result["model_size"] = sum(p.numel() for p in model.parameters()) / 1_000_000

        result["success"] = True

        # 清理
        del processor
        del model
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    except Exception as e:
        result["error"] = str(e)

    return result


def format_size(bytes_size: int) -> str:
    """格式化文件大小"""
    for unit in ["B", "KB", "MB", "GB"]:
        if bytes_size < 1024.0:
            return f"{bytes_size:.2f} {unit}"
        bytes_size /= 1024.0
    return f"{bytes_size:.2f} TB"


def main():
    """主函数"""
    print("╔════════════════════════════════════════════════════════════════════╗")
    print("║        离线模型验证工具 - 检查模型是否可以离线加载                  ║")
    print("╚════════════════════════════════════════════════════════════════════╝")

    cache_dir = "./models"

    # 1. 检查模型目录
    print(f"\n{'='*70}")
    print("1️⃣ 检查模型目录")
    print(f"{'='*70}")

    check_results = check_model_directory(cache_dir)

    if not check_results["exists"]:
        print(f"\n❌ 错误: 模型目录不存在: {os.path.abspath(cache_dir)}")
        print("\n请先下载模型:")
        print("  python3 download_models.py")
        sys.exit(1)

    print(f"✅ 模型目录存在: {os.path.abspath(cache_dir)}")
    print(f"📊 找到 {len(check_results['models_found'])} 个模型")
    print(f"💾 总大小: {format_size(check_results['total_size'])}")
    print(f"📄 文件数: {check_results['files_count']}")

    # 2. 列出所有模型
    if check_results["models_found"]:
        print(f"\n{'='*70}")
        print("2️⃣ 模型详情")
        print(f"{'='*70}")

        for i, model_info in enumerate(check_results["models_found"], 1):
            print(f"\n模型 {i}: {model_info['name']}")
            print(f"  📁 路径: {model_info['path']}")
            print(f"  💾 大小: {format_size(model_info['size'])}")
            print(f"  ✓ Snapshots: {'✅' if model_info['has_snapshots'] else '❌'}")
            print(f"  ✓ Blobs: {'✅' if model_info['has_blobs'] else '❌'}")
            print(f"  ✓ Refs: {'✅' if model_info['has_refs'] else '❌'}")

            # 显示关键文件
            key_files = [
                "config.json",
                "preprocessor_config.json",
                "model.safetensors",
                "pytorch_model.bin",
            ]
            found_files = [f for f in key_files if f in model_info["files"]]
            if found_files:
                print(f"  📄 关键文件: {', '.join(found_files)}")

    # 3. 测试离线加载
    print(f"\n{'='*70}")
    print("3️⃣ 测试离线加载")
    print(f"{'='*70}")

    try:
        import torch
        from transformers import AutoImageProcessor, AutoModelForImageToImage
    except ImportError:
        print("\n⚠️  跳过加载测试: 未安装 transformers 库")
        print("   如需测试加载，请安装: pip install transformers torch")
        return

    all_success = True

    for i, model_info in enumerate(check_results["models_found"], 1):
        print(f"\n[{i}/{len(check_results['models_found'])}] 测试模型: {model_info['name']}")

        test_result = test_offline_loading(model_info["name"], cache_dir)

        if test_result["success"]:
            print(f"   ✅ 离线加载成功")
            print(f"   📊 模型参数: {test_result['model_size']:.2f}M")
        else:
            print(f"   ❌ 离线加载失败")
            print(f"   错误: {test_result['error']}")
            all_success = False

    # 4. 生成报告
    print(f"\n{'='*70}")
    print("📊 验证报告")
    print(f"{'='*70}")

    if all_success and check_results["models_found"]:
        print("\n✅ 所有模型验证通过！")
        print("\n✨ 模型可以在离线环境中使用")
        print("\n📝 下一步:")
        print("  1. 压缩模型目录:")
        print("     tar -czf models.tar.gz models/")
        print("\n  2. 传输到离线服务器")
        print("\n  3. 解压并启动服务:")
        print("     tar -xzf models.tar.gz")
        print("     docker-compose up -d")
        print("\n📖 详细部署指南: docs/OFFLINE_DEPLOYMENT.md")
    else:
        print("\n❌ 验证失败")
        print("\n请检查:")
        print("  - 模型文件是否完整")
        print("  - 是否有必要的权限")
        print("  - transformers 版本是否兼容")
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n❌ 用户中断验证")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ 发生错误: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)
