# 化学分子式图像数据集 - 项目总结

## 已完成的工作

### 1. 图像提取
- ✅ 从 10 篇化学文献 PDF 中成功提取了 **168 张图像**
- ✅ 图像按文章分类存储在 `extracted_images/article_1` 到 `article_10` 文件夹中
- ✅ 图像格式：主要为 JPEG，部分 PNG
- ✅ 总大小：约 57 MB

### 2. 数据集结构
```
benchmark/
├── extracted_images/
│   ├── article_1/  (26 张图像, 5.0MB)
│   ├── article_2/  (29 张图像, 16MB)
│   ├── article_3/  (13 张图像, 752KB)
│   ├── article_4/  (27 张图像, 25MB)
│   ├── article_5/  (11 张图像, 2.3MB)
│   ├── article_6/  (17 张图像, 4.4MB)
│   ├── article_7/  (11 张图像, 764KB)
│   ├── article_8/  (19 张图像, 1.6MB)
│   ├── article_9/  (2 张图像, 56KB)
│   └── article_10/ (13 张图像, 969KB)
├── benchmark.md (主标注文件，2047 行)
├── extract_molecules_simple.py (图像提取脚本)
├── extract_captions.py (图注提取脚本)
└── 10 篇原始 PDF 文献
```

### 3. benchmark.md 文件格式
已生成的标注文件包含：
- 文章标题和索引
- 每张图像的索引编号（如 1.1, 1.2...）
- 图像文件路径
- 图像预览（Markdown 格式）
- 图像特征字段（待完善）
- 对应 GT 字段（待补充）

## 待完成的工作

### 手动标注任务
由于 PDF 文本提取的技术限制，以下内容需要**手动补充**：

#### 1. 图像特征标注
查看每张图像，补充：
- 图像类型（分子结构式、反应式、光谱图等）
- 图像中的关键元素描述
- 图注编号（Fig. X）

#### 2. Ground Truth (GT) 标注
从原始 PDF 文献中提取：
- 图像对应的原文描述
- 分子式的化学组成
- 分子的键连接方式
- 立体构型信息
- 其他化学性质描述

**示例格式**（参考您提供的例子）：
```markdown
**图像特征**：并排展示了单糖的组成、连接方式和立体构型的微小差异。

**对应 GT**：组成差异（Composition）：β-D-glucose (葡萄糖) 的 C4 羟基在赤道键上，
而 β-D-galactose (半乳糖) 的 C4 羟基在直立键上。连接性差异（Connectivity）：
1-4 连接（C1 与 C4 相连）对比 1-3 连接（C1 与 C3 相连）。构型差异（Configuration）：
α-linkage 代表 1,2-cis 顺式连接，β-linkage 代表 1,2 trans 反式连接。
```

## 改进图注提取的方法

### 方案 1：安装 PyMuPDF（推荐）
如果解决了网络代理问题，可以安装专业的 PDF 处理库：

```bash
# 方法 1：临时关闭系统代理后安装
pip install PyMuPDF

# 方法 2：使用 conda
conda install -c conda-forge pymupdf

# 方法 3：下载 wheel 文件手动安装
# 访问 https://github.com/pymupdf/PyMuPDF/releases
# 下载适合 Python 3.7 Windows AMD64 的 .whl 文件
pip install PyMuPDF-x.x.x-cp37-cp37m-win_amd64.whl
```

安装后运行：
```bash
python extract_molecules.py
```

### 方案 2：使用在线工具
- Adobe Acrobat Reader：可以复制 PDF 文本
- pdftotext 工具：命令行 PDF 转文本工具
- 在线 PDF 转换服务

### 方案 3：人工标注（最准确）
直接打开 PDF 文献，手动将图注和描述复制到 benchmark.md 中。

## 下一步操作建议

### 优先级 1：质量检查
```bash
# 查看提取的图像质量
cd extracted_images/article_1
# 在文件管理器中浏览图像

# 删除非分子式图像（如 logo、页眉等）
# 手动筛选出化学结构图
```

### 优先级 2：补充标注
1. 打开 benchmark.md
2. 打开对应的 PDF 文献
3. 逐个图像补充：
   - 找到 PDF 中对应的图
   - 复制图注文本到"图像特征"
   - 复制原文描述到"对应 GT"

### 优先级 3：数据集验证
完成标注后，用于 RAG 检索评估：
- 验证图像与文本描述的对应关系
- 检查 GT 标注的完整性和准确性
- 测试检索系统的召回率和准确率

## 脚本使用说明

### extract_molecules_simple.py
功能：从 PDF 中提取嵌入的图像（JPEG/PNG）

```bash
python extract_molecules_simple.py
```

### extract_captions.py
功能：尝试从 PDF 提取图注文本并更新 benchmark.md

```bash
python extract_captions.py
```

注意：由于 PDF 压缩编码的限制，当前版本无法有效提取图注，需要配合 PyMuPDF 使用。

## 文件清单

- ✅ `benchmark.md` - 主标注文件（2047 行，168 个图像条目）
- ✅ `extracted_images/` - 提取的图像文件夹（168 张图像）
- ✅ `extract_molecules_simple.py` - 图像提取脚本
- ✅ `extract_captions.py` - 图注提取脚本
- ✅ `install_instructions.md` - PyMuPDF 安装指南
- ✅ 本文件 (`README.md`) - 项目总结

## 联系与反馈

如需进一步处理或有问题，可以：
1. 查看 `install_instructions.md` 解决库安装问题
2. 手动编辑 `benchmark.md` 补充标注
3. 使用专业 PDF 工具重新提取图注

---

**创建时间**：2026-06-08  
**图像总数**：168 张  
**文献数量**：10 篇  
**状态**：图像提取完成，待人工标注
