import fitz  # PyMuPDF
import os
from pathlib import Path
import re

def extract_text_near_image(page, img_rect):
    """
    提取图像附近的文本（图注）
    """
    # 扩展图像区域以包含附近的文本
    search_rect = fitz.Rect(
        img_rect.x0 - 50,
        img_rect.y0 - 100,  # 向上扩展
        img_rect.x1 + 50,
        img_rect.y1 + 200   # 向下扩展（图注通常在图下方）
    )

    # 获取该区域的文本
    text = page.get_text("text", clip=search_rect)
    return text.strip()

def extract_figure_captions_from_page(page):
    """
    从整个页面提取所有图注
    """
    text = page.get_text("text")

    # 多种图注模式
    patterns = [
        r'(Fig\.?\s+\d+[a-zA-Z]?[^\n]{0,200})',
        r'(Figure\s+\d+[a-zA-Z]?[^\n]{0,200})',
        r'(Scheme\s+\d+[a-zA-Z]?[^\n]{0,200})',
        r'(Chart\s+\d+[a-zA-Z]?[^\n]{0,200})',
    ]

    captions = []
    for pattern in patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        captions.extend(matches)

    return captions

def extract_images_and_captions(pdf_path, output_dir, article_index):
    """
    从 PDF 中提取图像和对应的文本描述
    """
    doc = fitz.open(pdf_path)
    article_name = Path(pdf_path).stem

    images_info = []
    image_counter = 0

    for page_num in range(len(doc)):
        page = doc[page_num]

        # 提取页面上的所有图注
        page_captions = extract_figure_captions_from_page(page)

        # 提取图像
        image_list = page.get_images()

        for img_index, img in enumerate(image_list):
            try:
                xref = img[0]

                # 获取图像
                base_image = doc.extract_image(xref)
                image_bytes = base_image["image"]
                image_ext = base_image["ext"]

                # 获取图像在页面上的位置
                img_rects = page.get_image_rects(xref)
                img_rect = img_rects[0] if img_rects else None

                # 提取图像附近的文本
                nearby_text = ""
                if img_rect:
                    nearby_text = extract_text_near_image(page, img_rect)

                # 尝试匹配图注
                caption = ""
                if nearby_text:
                    # 在附近文本中查找图注
                    for pattern in [r'(Fig\.?\s+\d+[^\n]{0,150})',
                                   r'(Figure\s+\d+[^\n]{0,150})',
                                   r'(Scheme\s+\d+[^\n]{0,150})']:
                        match = re.search(pattern, nearby_text, re.IGNORECASE)
                        if match:
                            caption = match.group(1).strip()
                            break

                # 如果附近没找到，使用页面级别的图注
                if not caption and img_index < len(page_captions):
                    caption = page_captions[img_index]

                # 保存图像
                image_filename = f"article_{article_index}_img_{image_counter}.{image_ext}"
                image_path = os.path.join(output_dir, image_filename)

                with open(image_path, "wb") as img_file:
                    img_file.write(image_bytes)

                images_info.append({
                    'image_filename': image_filename,
                    'page_num': page_num + 1,
                    'caption': caption,
                    'nearby_text': nearby_text[:300] if nearby_text else "",  # 限制长度
                    'article_name': article_name
                })

                image_counter += 1

            except Exception as e:
                print(f"  警告：第 {page_num+1} 页图像 {img_index} 提取失败: {e}")
                continue

    doc.close()
    return images_info, article_name

def create_benchmark_md(all_images_info, output_path):
    """
    创建 benchmark.md 文件，包含图注
    """
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write("# 化学分子式图像标注数据集\n\n")
        f.write("> 本数据集用于化学文献中分子式图像的检索与理解评估\n\n")

        # 按文章分组
        articles = {}
        for info in all_images_info:
            article = info['article_name']
            if article not in articles:
                articles[article] = []
            articles[article].append(info)

        # 写入每篇文章的信息
        for article_name, images in articles.items():
            f.write(f"## 文章：{article_name}\n\n")

            for idx, img_info in enumerate(images, 1):
                f.write(f"### 图像 {idx}\n\n")
                f.write(f"**图像文件**：`{img_info['image_filename']}`\n\n")
                f.write(f"**页码**：第 {img_info['page_num']} 页\n\n")
                f.write(f"![{img_info['image_filename']}]({img_info['image_filename']})\n\n")

                # 图像特征（图注）
                if img_info['caption']:
                    f.write(f"**图像特征**：{img_info['caption']}\n\n")
                else:
                    f.write(f"**图像特征**：未找到图注\n\n")

                # 如果有附近的文本，也记录下来
                if img_info['nearby_text'] and not img_info['caption']:
                    f.write(f"**附近文本**：{img_info['nearby_text']}\n\n")

                f.write(f"**对应 GT**：（待补充 - 需要从原文中提取具体的分子结构描述）\n\n")
                f.write("---\n\n")

def main():
    # 设置路径
    base_dir = Path(r"D:\qiyuan\benchmark")
    output_dir = base_dir / "extracted_images_complete"
    output_dir.mkdir(exist_ok=True)

    # 获取所有 PDF 文件
    pdf_files = sorted(list(base_dir.glob("*.pdf")))
    print(f"找到 {len(pdf_files)} 篇文章")

    all_images_info = []

    # 处理每个 PDF
    for idx, pdf_path in enumerate(pdf_files, 1):
        print(f"正在处理第 {idx} 篇文章: {pdf_path.name}")
        try:
            images_info, article_name = extract_images_and_captions(
                str(pdf_path),
                str(output_dir),
                idx
            )
            all_images_info.extend(images_info)
            print(f"  提取了 {len(images_info)} 张图像")

            # 显示一些图注示例
            captions_found = [info['caption'] for info in images_info if info['caption']]
            if captions_found:
                print(f"  找到 {len(captions_found)} 个图注，示例：")
                for cap in captions_found[:3]:
                    print(f"    - {cap[:80]}...")

        except Exception as e:
            print(f"  处理出错: {e}")

    # 创建 benchmark.md
    benchmark_path = base_dir / "benchmark_complete.md"
    create_benchmark_md(all_images_info, str(benchmark_path))
    print(f"\n完成！共提取 {len(all_images_info)} 张图像")
    print(f"图像保存在: {output_dir}")
    print(f"标注文件: {benchmark_path}")

if __name__ == "__main__":
    main()
