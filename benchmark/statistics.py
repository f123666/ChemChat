#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据集统计脚本
"""
import os
from pathlib import Path

def generate_statistics():
    base_dir = Path(r"D:\qiyuan\benchmark")
    output_dir = base_dir / "extracted_images"

    print("=" * 60)
    print("化学分子式图像数据集 - 统计报告")
    print("=" * 60)
    print()

    # 统计每篇文章的图像数量
    articles = []
    total_images = 0
    total_size = 0

    for i in range(1, 11):
        article_dir = output_dir / f"article_{i}"
        if article_dir.exists():
            images = list(article_dir.glob("*.jpg")) + list(article_dir.glob("*.png"))
            size = sum(img.stat().st_size for img in images)

            articles.append({
                'id': i,
                'count': len(images),
                'size_mb': size / (1024 * 1024)
            })

            total_images += len(images)
            total_size += size

    print(f"文献总数：10 篇")
    print(f"图像总数：{total_images} 张")
    print(f"总大小：{total_size / (1024 * 1024):.2f} MB")
    print()

    print("各文章图像分布：")
    print("-" * 60)
    print(f"{'文章编号':<10} {'图像数量':<10} {'大小 (MB)':<15} {'占比':<10}")
    print("-" * 60)

    for article in articles:
        percentage = (article['count'] / total_images) * 100
        print(f"{article['id']:<10} {article['count']:<10} {article['size_mb']:<15.2f} {percentage:<10.1f}%")

    print("-" * 60)
    print()

    # 统计图像格式
    jpg_count = 0
    png_count = 0

    for article in articles:
        article_dir = output_dir / f"article_{article['id']}"
        jpg_count += len(list(article_dir.glob("*.jpg")))
        png_count += len(list(article_dir.glob("*.png")))

    print(f"图像格式分布：")
    print(f"  JPEG: {jpg_count} 张 ({jpg_count/total_images*100:.1f}%)")
    print(f"  PNG:  {png_count} 张 ({png_count/total_images*100:.1f}%)")
    print()

    # 文件状态
    print("文件清单：")
    print(f"  ✓ benchmark.md - 主标注文件")
    print(f"  ✓ extracted_images/ - 图像文件夹（{total_images} 张图像）")
    print(f"  ✓ extract_molecules_simple.py - 图像提取脚本")
    print(f"  ✓ extract_captions.py - 图注提取脚本")
    print(f"  ✓ README.md - 项目说明")
    print(f"  ✓ install_instructions.md - 安装指南")
    print()

    print("数据集状态：")
    print("  ✓ 图像提取：已完成")
    print("  ⧗ 图注提取：需要 PyMuPDF 或手动标注")
    print("  ⧗ GT 标注：待人工补充")
    print()

    print("=" * 60)

if __name__ == "__main__":
    generate_statistics()
