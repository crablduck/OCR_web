"""
快速检查 PDF 信息
"""
import os

pdf_path = r"D:\learn_code\JupyterProject\test_pdf.pdf"

if os.path.exists(pdf_path):
    size = os.path.getsize(pdf_path)
    print(f"PDF 文件信息:")
    print(f"  路径: {pdf_path}")
    print(f"  大小: {size / 1024:.2f} KB")
    print(f"\n⚠️  需要 PaddleOCR 才能准确识别页数")
    print(f"   运行 ocr_gpu_benchmark.py 查看详细信息")
else:
    print(f"❌ 文件不存在: {pdf_path}")
