# 快速开始指南

## 📦 数据集内容

您现在拥有一个完整的化学分子式图像标注数据集：

- **629 张**化学图像（来自 10 篇文献）
- **441 张**图像已自动提取图注（70.1%）
- 完整的 `benchmark_complete.md` 标注文件
- 所有图像存储在 `extracted_images_complete/` 文件夹

## 🚀 立即使用

### 1. 查看数据集
```bash
# 查看标注文件
notepad benchmark_complete.md

# 或使用 VS Code
code benchmark_complete.md

# 浏览图像
explorer extracted_images_complete
```

### 2. 数据集结构
```
benchmark/
├── benchmark_complete.md          # 主标注文件（推荐使用）
├── extracted_images_complete/     # 图像文件夹（629张）
│   ├── article_1_img_0.jpeg
│   ├── article_1_img_1.png
│   └── ...
├── FINAL_REPORT.md               # 完成报告
└── extract_complete.py           # 提取脚本
```

### 3. 标注文件格式

每个图像条目：
```markdown
### 图像 X

**图像文件**：`article_X_img_Y.{ext}`
**页码**：第 N 页
![...](...)
**图像特征**：Fig. X ... (自动提取的图注)
**对应 GT**：（待补充 - 需手动添加详细描述）
```

## ✏️ 完善标注（可选）

### 步骤 1：打开文件
```bash
code benchmark_complete.md
```

### 步骤 2：找到需要补充的条目
搜索：`（待补充`

### 步骤 3：添加 Ground Truth
从原文 PDF 复制分子描述，替换占位符：

**示例**：
```markdown
**对应 GT**：该分子为铂(IV)配合物，具有八面体构型。轴向配体为两个羟基，
赤道平面包含两个氨基和两个氯离子。该配合物在还原条件下可转化为顺铂。
```

## 📊 数据集统计

运行统计脚本：
```bash
python statistics.py
```

或查看 `FINAL_REPORT.md`

## 🎯 推荐用途

### 1. RAG 检索评估
```python
# 示例：加载数据集
import json
images = []
with open('benchmark_complete.md', 'r', encoding='utf-8') as f:
    # 解析图像路径和描述
    pass
```

### 2. 多模态学习
- 图像-文本匹配训练
- 化学结构识别
- 跨模态检索

### 3. 问答系统
- 基于分子结构的问答
- 化学知识图谱构建

## 🔍 数据质量

### 优点
✅ **大规模**：629 张图像  
✅ **高质量**：来自权威期刊  
✅ **带标注**：70% 图像有图注  
✅ **结构化**：标准 Markdown 格式

### 注意事项
⚠️ 包含部分非化学结构图（logo、页眉等），建议人工筛选  
⚠️ 部分图注被截断，需要补充完整  
⚠️ GT 标注需要手动添加

## 📚 相关文件

- `FINAL_REPORT.md` - 详细完成报告
- `README.md` - 项目说明
- `extract_complete.py` - 提取脚本（需要 PyMuPDF）
- `benchmark_complete.md` - **主标注文件**（使用这个！）

## 💡 提示

1. **优先使用 `benchmark_complete.md`**（而非 `benchmark.md`）
2. 图像文件在 `extracted_images_complete/` 文件夹
3. 图注已自动提取，GT 需要手动补充
4. 建议先筛选图像，删除非化学结构图

## ❓ 常见问题

**Q: 为什么有些图像没有图注？**  
A: 约 30% 的图像是 logo、页眉等非内容图像，或者图注位置特殊导致未能提取。

**Q: 如何补充完整图注？**  
A: 打开对应的 PDF 文献，查找图像所在页，复制完整图注文本。

**Q: GT 标注应该包含什么？**  
A: 分子的化学组成、键连接方式、立体构型、以及原文中的详细描述。

**Q: 可以重新运行提取吗？**  
A: 可以！使用 qwen_eval 环境：
```bash
E:/Anaconda/envs/qwen_eval/python.exe extract_complete.py
```

---

**开始使用您的化学分子式图像数据集吧！** 🎉
