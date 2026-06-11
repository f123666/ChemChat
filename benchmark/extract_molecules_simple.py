"""
简化版 PDF 图像提取脚本 - 不依赖外部库
使用纯 Python 解析 PDF 结构并提取图像
"""
import os
import re
from pathlib import Path

def extract_images_from_pdf_basic(pdf_path, output_dir):
    """
    使用基本方法从 PDF 中提取嵌入的图像
    注意：这是一个简化版本，可能无法提取所有类型的图像
    """
    with open(pdf_path, 'rb') as f:
        pdf_data = f.read()

    images = []

    # 查找 JPEG 图像 (标识符: FF D8 FF)
    jpeg_pattern = b'\xff\xd8\xff'
    jpeg_end = b'\xff\xd9'

    pos = 0
    img_count = 0
    while True:
        start = pdf_data.find(jpeg_pattern, pos)
        if start == -1:
            break

        end = pdf_data.find(jpeg_end, start)
        if end == -1:
            break

        # 提取图像数据
        image_data = pdf_data[start:end+2]

        # 保存图像
        filename = f"img_{img_count}.jpg"
        filepath = os.path.join(output_dir, filename)

        with open(filepath, 'wb') as img_file:
            img_file.write(image_data)

        images.append(filename)
        img_count += 1
        pos = end + 2

    # 查找 PNG 图像 (标识符: 89 50 4E 47)
    png_pattern = b'\x89\x50\x4e\x47\x0d\x0a\x1a\x0a'
    png_end = b'\x49\x45\x4e\x44\xae\x42\x60\x82'

    pos = 0
    while True:
        start = pdf_data.find(png_pattern, pos)
        if start == -1:
            break

        end = pdf_data.find(png_end, start)
        if end == -1:
            break

        # 提取图像数据
        image_data = pdf_data[start:end+8]

        # 保存图像
        filename = f"img_{img_count}.png"
        filepath = os.path.join(output_dir, filename)

        with open(filepath, 'wb') as img_file:
            img_file.write(image_data)

        images.append(filename)
        img_count += 1
        pos = end + 8

    return images

def extract_text_from_pdf_basic(pdf_path):
    """
    尝试从 PDF 中提取文本（非常基础的方法）
    """
    try:
        with open(pdf_path, 'rb') as f:
            pdf_data = f.read()

        # 尝试解码为文本并提取可读内容
        text = pdf_data.decode('latin-1', errors='ignore')

        # 查找图注模式
        fig_patterns = re.findall(r'(Fig\.?\s*\d+[^\n]{0,200})', text, re.IGNORECASE)

        return fig_patterns
    except Exception as e:
        print(f"文本提取失败: {e}")
        return []

def main():
    base_dir = Path(r"D:\qiyuan\benchmark")
    output_dir = base_dir / "extracted_images"
    output_dir.mkdir(exist_ok=True)

    # 获取所有 PDF 文件
    pdf_files = list(base_dir.glob("*.pdf"))
    print(f"找到 {len(pdf_files)} 篇文章")

    all_data = []

    for idx, pdf_path in enumerate(pdf_files, 1):
        print(f"\n处理第 {idx} 篇: {pdf_path.name}")

        article_name = pdf_path.stem
        article_dir = output_dir / f"article_{idx}"
        article_dir.mkdir(exist_ok=True)

        try:
            # 提取图像
            images = extract_images_from_pdf_basic(str(pdf_path), str(article_dir))
            print(f"  提取了 {len(images)} 张图像")

            # 提取文本（图注）
            captions = extract_text_from_pdf_basic(str(pdf_path))
            print(f"  找到 {len(captions)} 个图注")

            all_data.append({
                'article_name': article_name,
                'images': images,
                'captions': captions,
                'article_dir': article_dir
            })

        except Exception as e:
            print(f"  处理失败: {e}")

    # 创建 benchmark.md
    benchmark_path = base_dir / "benchmark.md"
    with open(benchmark_path, 'w', encoding='utf-8') as f:
        f.write("# 化学分子式图像标注数据集\n\n")
        f.write("> 本数据集用于化学文献中分子式图像的检索与理解评估\n\n")

        for data in all_data:
            f.write(f"## 文章：{data['article_name']}\n\n")

            for i, img in enumerate(data['images'], 1):
                f.write(f"### 图像 {i}\n\n")
                f.write(f"**图像文件**：`{data['article_dir'].name}/{img}`\n\n")

                img_path = data['article_dir'] / img
                f.write(f"![{img}]({img_path.relative_to(base_dir)})\n\n")

                # 尝试匹配图注
                caption = data['captions'][i-1] if i <= len(data['captions']) else "未找到图注"
                f.write(f"**图像特征**：{caption}\n\n")

                f.write(f"**对应 GT**：（需要从原文中手动补充具体的分子结构描述）\n\n")
                f.write("---\n\n")

    print(f"\n完成！")
    print(f"图像保存在: {output_dir}")
    print(f"标注文件: {benchmark_path}")
    print(f"\n注意：此脚本使用简化方法提取图像，可能无法提取所有图像。")
    print(f"建议安装 PyMuPDF 以获得更好的提取效果。")

if __name__ == "__main__":
    main()
