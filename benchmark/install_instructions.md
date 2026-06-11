# PDF 图像提取工具安装说明

由于当前环境的网络代理配置问题，无法直接通过 pip 安装 PyMuPDF。请按以下步骤手动安装：

## 方案 1：手动下载并安装 PyMuPDF

1. 访问 PyMuPDF 的官方下载页面（使用浏览器）：
   https://github.com/pymupdf/PyMuPDF/releases

2. 下载适合 Python 3.7 + Windows AMD64 的 wheel 文件：
   `PyMuPDF-1.23.x-cp37-cp37m-win_amd64.whl`

3. 将下载的文件放到当前目录，然后运行：
   ```bash
   pip install PyMuPDF-1.23.x-cp37-cp37m-win_amd64.whl
   ```

## 方案 2：使用命令行工具

如果您的系统安装了 Poppler 工具集，可以使用 `pdfimages` 命令：

```bash
# 提取所有图像
pdfimages -all input.pdf output_prefix
```

## 方案 3：临时禁用系统代理

1. 打开 Windows 设置 -> 网络和 Internet -> 代理
2. 临时关闭代理服务器
3. 运行：`pip install PyMuPDF`
4. 安装完成后重新启用代理

## 方案 4：使用 conda（如果已安装）

```bash
conda install -c conda-forge pymupdf
```

安装完成后，运行提取脚本：
```bash
python extract_molecules.py
```
