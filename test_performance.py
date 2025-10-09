#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Performance Test Script

测试优化后的性能改进
"""

import asyncio
import base64
import io
import time

from PIL import Image


async def test_single_image_performance():
    """测试单张图片处理性能"""
    from src.image_generator_service.model import ImageSuperResolutionModelManager
    from src.image_generator_service.schemas import GenerationOptions

    # 创建测试图片
    test_img = Image.new("RGB", (512, 512), color="red")

    # 初始化模型
    print("初始化模型...")
    model_manager = ImageSuperResolutionModelManager(
        model_name="caidas/swin2SR-lightweight-x2-64",
        device="cuda",  # 或 "cpu"
        cache_dir="./models",
    )

    # 加载模型
    print("加载模型...")
    await model_manager.load_model()
    print("模型加载完成！")

    # 测试单图性能
    options = GenerationOptions(format="png")

    print("\n" + "=" * 60)
    print("性能测试：单张 512x512 图片")
    print("=" * 60)

    # 预热
    print("\n预热运行...")
    await model_manager.enhance_images([test_img], options)

    # 正式测试
    num_tests = 5
    times = []

    for i in range(num_tests):
        start = time.time()
        enhanced = await model_manager.enhance_images([test_img], options)
        elapsed = time.time() - start
        times.append(elapsed)
        print(f"第 {i+1} 次: {elapsed:.2f}秒")

    avg_time = sum(times) / len(times)
    print(f"\n平均耗时: {avg_time:.2f}秒")
    print(f"最快: {min(times):.2f}秒")
    print(f"最慢: {max(times):.2f}秒")

    # 测试大图性能
    print("\n" + "=" * 60)
    print("性能测试：单张 2000x2000 图片")
    print("=" * 60)

    large_img = Image.new("RGB", (2000, 2000), color="blue")

    start = time.time()
    enhanced = await model_manager.enhance_images([large_img], options)
    elapsed = time.time() - start

    print(f"处理耗时: {elapsed:.2f}秒")

    # 清理
    await model_manager.cleanup()

    print("\n" + "=" * 60)
    print("测试完成！")
    print("=" * 60)

    if avg_time < 3:
        print("✅ 性能优化成功！单图处理 < 3秒")
    elif avg_time < 5:
        print("⚠️  性能尚可，但仍有优化空间")
    else:
        print("❌ 性能较差，需要进一步优化")


if __name__ == "__main__":
    asyncio.run(test_single_image_performance())
