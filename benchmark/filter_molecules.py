import fitz  # PyMuPDF
import os
from pathlib import Path
import re

def is_likely_molecule_image(image_path, min_size_kb=10):
    """
    判断图像是否可能是分子结构图
    基于文件大小的简单启发式方法
    """
    try:
        # 检查文件大小
        file_size_kb = os.path.getsize(image_path) / 1024
        if file_size_kb < min_size_kb:
            return False, "文件太小（可能是logo或图标）"

        # 非常小的文件通常是图标
        if file_size_kb < 1:
            return False, f"文件太小 ({file_size_kb:.1f}KB)"

        return True, f"可能的分子图 ({file_size_kb:.1f}KB)"

    except Exception as e:
        return False, f"打开失败: {e}"

def extract_full_caption_and_description(pdf_path, page_num, caption_hint):
    """
    从 PDF 中提取完整的图注和相关描述
    """
    doc = fitz.open(pdf_path)

    full_text = ""
    descriptions = []

    # 提取该页和前后页的文本
    for offset in [0, 1, -1]:
        page_idx = page_num - 1 + offset
        if 0 <= page_idx < len(doc):
            page = doc[page_idx]
            full_text += page.get_text("text") + "\n"

    doc.close()

    # 清理文本
    full_text = ' '.join(full_text.split())

    # 尝试提取图注编号
    fig_match = re.search(r'(Fig\.?\s*\d+[a-zA-Z]?|Scheme\s*\d+[a-zA-Z]?|Chart\s*\d+[a-zA-Z]?)',
                         caption_hint, re.IGNORECASE)

    if fig_match:
        fig_number = fig_match.group(1)

        # 查找完整图注（图注通常以句号结尾）
        pattern = rf'{re.escape(fig_number)}[^.]*?\.(?:\s+[^.]*?\.)*'
        caption_matches = re.findall(pattern, full_text, re.IGNORECASE)

        if caption_matches:
            # 取最长的匹配作为完整图注
            full_caption = max(caption_matches, key=len)

            # 尝试提取分子描述（关键词法）
            molecule_keywords = [
                r'structure', r'compound', r'molecule', r'complex',
                r'synthesis', r'reaction', r'mechanism', r'configuration',
                r'stereochemistry', r'bond', r'ligand', r'coordination',
                r'substituent', r'derivative', r'isomer', r'conformer'
            ]

            # 在图注后的文本中查找分子描述
            caption_pos = full_text.find(full_caption)
            if caption_pos != -1:
                # 提取图注后 1000 字符的文本
                context = full_text[caption_pos:caption_pos+1000]

                # 按句子分割
                sentences = re.split(r'(?<=[.!?])\s+', context)

                # 筛选包含分子相关关键词的句子
                for sentence in sentences[:10]:  # 只看前10句
                    if any(re.search(kw, sentence, re.IGNORECASE) for kw in molecule_keywords):
                        descriptions.append(sentence.strip())

            return full_caption, descriptions

    return caption_hint, []

def filter_and_annotate_molecules(base_dir):
    """
    筛选分子图像并提取完整标注
    """
    base_dir = Path(base_dir)
    image_dir = base_dir / "extracted_images_complete"
    pdf_files = sorted(list(base_dir.glob("*.pdf")))

    # 读取现有的 benchmark_complete.md
    benchmark_file = base_dir / "benchmark_complete.md"
    with open(benchmark_file, 'r', encoding='utf-8') as f:
        content = f.read()

    # 解析图像信息
    pattern = r'### 图像 (\d+)\n\n\*\*图像文件\*\*：`([^`]+)`\n\n\*\*页码\*\*：第 (\d+) 页.*?\*\*图像特征\*\*：([^\n]+)'
    matches = re.findall(pattern, content, re.DOTALL)

    print(f"找到 {len(matches)} 个图像条目")

    high_quality_images = []

    for idx, (img_num, img_filename, page_num, caption) in enumerate(matches, 1):
        img_path = image_dir / img_filename

        if not img_path.exists():
            continue

        # 判断是否是分子图像
        is_molecule, reason = is_likely_molecule_image(str(img_path))

        # 提取文章编号
        article_match = re.search(r'article_(\d+)_', img_filename)
        if not article_match:
            continue

        article_num = int(article_match.group(1))

        print(f"\r处理 {idx}/{len(matches)}: {img_filename[:40]:40} - {reason}", end="")

        if is_molecule and "未找到图注" not in caption:
            # 这是一个候选的高质量分子图像

            # 获取对应的 PDF
            if article_num <= len(pdf_files):
                pdf_path = pdf_files[article_num - 1]

                # 提取完整图注和描述
                full_caption, descriptions = extract_full_caption_and_description(
                    str(pdf_path),
                    int(page_num),
                    caption
                )

                if descriptions:  # 只保留找到分子描述的图像
                    high_quality_images.append({
                        'img_num': img_num,
                        'filename': img_filename,
                        'page_num': page_num,
                        'caption': full_caption,
                        'descriptions': descriptions,
                        'article_num': article_num,
                        'article_name': pdf_files[article_num - 1].stem
                    })

    print(f"\n\n筛选结果：保留 {len(high_quality_images)} 张高质量分子图像（有分子描述）")

    return high_quality_images, pdf_files

def create_filtered_benchmark(high_quality_images, output_path):
    """
    创建筛选后的 benchmark 文件
    """
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write("# 化学分子式图像标注数据集（筛选版）\n\n")
        f.write("> 本数据集仅包含高质量的化学分子结构图像，且每张图像都有对应的分子描述\n\n")
        f.write(f"> **统计**：共 {len(high_quality_images)} 张图像\n\n")
        f.write("---\n\n")

        # 按文章分组
        articles = {}
        for img in high_quality_images:
            article_name = img['article_name']
            if article_name not in articles:
                articles[article_name] = []
            articles[article_name].append(img)

        # 写入每篇文章
        for article_name, images in articles.items():
            f.write(f"## 文章：{article_name}\n\n")
            f.write(f"> 包含 {len(images)} 张分子图像\n\n")

            for idx, img in enumerate(images, 1):
                f.write(f"### 图像 {idx}\n\n")
                f.write(f"**图像文件**：`{img['filename']}`\n\n")
                f.write(f"**页码**：第 {img['page_num']} 页\n\n")
                f.write(f"![{img['filename']}](extracted_images_complete/{img['filename']})\n\n")
                f.write(f"**图像特征（图注）**：{img['caption']}\n\n")

                # 写入分子描述
                f.write(f"**分子描述（原文）**：\n\n")
                for desc in img['descriptions']:
                    f.write(f"- {desc}\n\n")

                f.write(f"**对应 GT（待完善）**：\n\n")
                f.write(f"```\n")
                f.write(f"组成（Composition）：[待补充]\n")
                f.write(f"连接性（Connectivity）：[待补充]\n")
                f.write(f"构型（Configuration）：[待补充]\n")
                f.write(f"其他特征：[待补充]\n")
                f.write(f"```\n\n")

                f.write("---\n\n")

def main():
    base_dir = Path(r"D:\qiyuan\benchmark")

    print("=" * 60)
    print("化学分子图像筛选与标注")
    print("=" * 60)
    print()

    # 筛选并标注
    high_quality_images, pdf_files = filter_and_annotate_molecules(base_dir)

    # 创建筛选后的 benchmark
    output_path = base_dir / "benchmark_filtered.md"
    create_filtered_benchmark(high_quality_images, output_path)

    print(f"\n筛选后的标注文件已保存：{output_path}")
    print(f"\n统计：")
    print(f"  原始图像：629 张")
    print(f"  筛选后：{len(high_quality_images)} 张")
    print(f"  保留率：{len(high_quality_images)/629*100:.1f}%")

    # 按文章统计
    print(f"\n各文章分布：")
    articles_count = {}
    for img in high_quality_images:
        article_num = img['article_num']
        articles_count[article_num] = articles_count.get(article_num, 0) + 1

    for article_num in sorted(articles_count.keys()):
        print(f"  文章 {article_num}: {articles_count[article_num]} 张")

if __name__ == "__main__":
    main()
