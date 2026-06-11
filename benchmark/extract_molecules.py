import fitz  # PyMuPDF
import os
from pathlib import Path
import re

def extract_images_and_text_from_pdf(pdf_path, output_dir, article_index):
    """
    从 PDF 中提取图像和对应的文本描述
    """
    doc = fitz.open(pdf_path)
    article_name = Path(pdf_path).stem

    images_info = []
    image_counter = 0

    for page_num in range(len(doc)):
        page = doc[page_num]

        # 提取页面文本
        page_text = page.get_text()

        # 提取图像
        image_list = page.get_images()

        for img_index, img in enumerate(image_list):
            xref = img[0]

            # 获取图像
            base_image = doc.extract_image(xref)
            image_bytes = base_image["image"]
            image_ext = base_image["ext"]

            # 保存图像
            image_filename = f"article_{article_index}_img_{image_counter}.{image_ext}"
            image_path = os.path.join(output_dir, image_filename)

            with open(image_path, "wb") as img_file:
                img_file.write(image_bytes)

            # 尝试查找图像相关的描述文本
            # 查找 "Fig" 或 "Figure" 开头的描述
            fig_pattern = r'(Fig\.?\s*\d+[^\n]*|Figure\s*\d+[^\n]*)'
            matches = re.findall(fig_pattern, page_text, re.IGNORECASE)

            # 获取图像周围的文本上下文
            description = ""
            if matches:
                # 取第一个匹配的图注
                fig_caption = matches[0] if len(matches) > img_index else matches[0]
                description = fig_caption.strip()

                # 尝试获取图注后的详细描述（接下来的几行文本）
                caption_pos = page_text.find(fig_caption)
                if caption_pos != -1:
                    # 提取图注后 500 个字符的内容
                    context_text = page_text[caption_pos:caption_pos+500]
                    # 取第一个句子或段落
                    sentences = context_text.split('.')
                    if len(sentences) > 1:
                        description = sentences[0] + '.' + (sentences[1] if len(sentences) > 1 else '')

            images_info.append({
                'image_filename': image_filename,
                'page_num': page_num + 1,
                'description': description,
                'article_name': article_name
            })

            image_counter += 1

    doc.close()
    return images_info, article_name

def create_benchmark_md(all_images_info, output_path):
    """
    创建 benchmark.md 文件
    """
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write("# 化学分子式图像标注数据集\n\n")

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
                f.write(f"**图像文件**：{img_info['image_filename']}\n\n")
                f.write(f"**页码**：第 {img_info['page_num']} 页\n\n")
                f.write(f"![{img_info['image_filename']}]({img_info['image_filename']})\n\n")
                f.write(f"**图像特征**：{img_info['description']}\n\n")
                f.write(f"**对应 GT**：（待补充 - 需要从原文中提取具体的分子结构描述）\n\n")
                f.write("---\n\n")

def main():
    # 设置路径
    base_dir = Path(r"D:\qiyuan\benchmark")
    output_dir = base_dir / "extracted_images"
    output_dir.mkdir(exist_ok=True)

    # 获取所有 PDF 文件
    pdf_files = list(base_dir.glob("*.pdf"))
    print(f"找到 {len(pdf_files)} 篇文章")

    all_images_info = []

    # 处理每个 PDF
    for idx, pdf_path in enumerate(pdf_files, 1):
        print(f"正在处理第 {idx} 篇文章: {pdf_path.name}")
        try:
            images_info, article_name = extract_images_and_text_from_pdf(
                str(pdf_path),
                str(output_dir),
                idx
            )
            all_images_info.extend(images_info)
            print(f"  提取了 {len(images_info)} 张图像")
        except Exception as e:
            print(f"  处理出错: {e}")

    # 创建 benchmark.md
    benchmark_path = base_dir / "benchmark.md"
    create_benchmark_md(all_images_info, str(benchmark_path))
    print(f"\n完成！共提取 {len(all_images_info)} 张图像")
    print(f"图像保存在: {output_dir}")
    print(f"标注文件: {benchmark_path}")

if __name__ == "__main__":
    main()
