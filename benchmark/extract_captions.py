"""
增强版 PDF 文本提取脚本
提取图注和相关描述文本
"""
import os
import re
from pathlib import Path
import struct

def extract_text_streams_from_pdf(pdf_path):
    """
    从 PDF 中提取文本流
    """
    with open(pdf_path, 'rb') as f:
        pdf_data = f.read()

    # 尝试查找所有文本流
    # PDF 文本通常在 stream...endstream 之间
    text_content = []

    # 方法1: 查找 BT...ET 块 (文本对象)
    bt_pattern = rb'BT\s+(.*?)\s+ET'
    matches = re.findall(bt_pattern, pdf_data, re.DOTALL)

    for match in matches:
        try:
            # 尝试解码文本
            text = match.decode('latin-1', errors='ignore')
            # 清理文本
            text = re.sub(r'[^\x20-\x7E\n]', '', text)
            if text.strip():
                text_content.append(text)
        except:
            pass

    # 方法2: 直接搜索可打印字符序列
    # 查找较长的可打印文本串
    printable_pattern = rb'[\x20-\x7E]{20,}'
    text_matches = re.findall(printable_pattern, pdf_data)

    for match in text_matches:
        try:
            text = match.decode('ascii', errors='ignore')
            if any(keyword in text.lower() for keyword in ['fig', 'figure', 'scheme', 'chart']):
                text_content.append(text)
        except:
            pass

    return '\n'.join(text_content)

def find_figure_captions(text):
    """
    从文本中查找图注
    """
    captions = []

    # 多种图注模式
    patterns = [
        r'(Fig\.?\s+\d+[a-z]?[\s\S]{0,300}?\.)',  # Fig. 1...
        r'(Figure\s+\d+[a-z]?[\s\S]{0,300}?\.)',  # Figure 1...
        r'(Scheme\s+\d+[a-z]?[\s\S]{0,300}?\.)',  # Scheme 1...
        r'(Chart\s+\d+[a-z]?[\s\S]{0,300}?\.)',   # Chart 1...
    ]

    for pattern in patterns:
        matches = re.findall(pattern, text, re.IGNORECASE | re.MULTILINE)
        captions.extend(matches)

    # 清理和去重
    cleaned_captions = []
    for cap in captions:
        # 移除多余空白
        cap = ' '.join(cap.split())
        if cap and len(cap) > 10 and cap not in cleaned_captions:
            cleaned_captions.append(cap)

    return cleaned_captions

def update_benchmark_with_captions():
    """
    更新 benchmark.md，添加提取的图注
    """
    base_dir = Path(r"D:\qiyuan\benchmark")
    pdf_files = sorted(base_dir.glob("*.pdf"))

    print(f"正在处理 {len(pdf_files)} 篇文章的文本提取...")

    # 为每篇文章提取图注
    article_captions = {}

    for idx, pdf_path in enumerate(pdf_files, 1):
        print(f"\n处理第 {idx} 篇: {pdf_path.name}")
        article_name = pdf_path.stem

        try:
            # 提取文本
            text = extract_text_streams_from_pdf(str(pdf_path))
            print(f"  提取文本长度: {len(text)} 字符")

            # 查找图注
            captions = find_figure_captions(text)
            print(f"  找到 {len(captions)} 个图注")

            if captions:
                for i, cap in enumerate(captions[:5], 1):  # 显示前5个
                    print(f"    {i}. {cap[:100]}...")

            article_captions[article_name] = captions

        except Exception as e:
            print(f"  处理失败: {e}")
            article_captions[article_name] = []

    # 重新生成 benchmark.md
    print("\n\n正在生成 benchmark.md...")
    benchmark_path = base_dir / "benchmark.md"
    output_dir = base_dir / "extracted_images"

    with open(benchmark_path, 'w', encoding='utf-8') as f:
        f.write("# 化学分子式图像标注数据集\n\n")
        f.write("> 本数据集用于化学文献中分子式图像的检索与理解评估\n\n")
        f.write("> **说明**：\n")
        f.write("> - 图像文件：提取的化学结构图像\n")
        f.write("> - 图像特征：从PDF中提取的图注（自动提取）\n")
        f.write("> - 对应 GT：需要从原文中手动补充的详细分子结构描述\n\n")
        f.write("---\n\n")

        for idx, pdf_path in enumerate(pdf_files, 1):
            article_name = pdf_path.stem
            article_dir = output_dir / f"article_{idx}"

            if not article_dir.exists():
                continue

            f.write(f"## 文章 {idx}：{article_name}\n\n")

            # 获取该文章的所有图像
            images = sorted(article_dir.glob("*.jpg")) + sorted(article_dir.glob("*.png"))

            captions = article_captions.get(article_name, [])

            for img_idx, img_path in enumerate(images, 1):
                f.write(f"### 图像 {idx}.{img_idx}\n\n")
                f.write(f"**图像文件**：`{article_dir.name}/{img_path.name}`\n\n")

                # 相对路径
                rel_path = img_path.relative_to(base_dir).as_posix()
                f.write(f"![{img_path.name}]({rel_path})\n\n")

                # 尝试匹配图注
                caption = ""
                if img_idx <= len(captions):
                    caption = captions[img_idx - 1]
                else:
                    caption = "未找到对应图注"

                f.write(f"**图像特征**：{caption}\n\n")
                f.write(f"**对应 GT**：（待补充 - 需要从原文中提取具体的分子结构描述）\n\n")
                f.write("---\n\n")

    print(f"\n完成！更新的文件: {benchmark_path}")

if __name__ == "__main__":
    update_benchmark_with_captions()
