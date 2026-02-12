"""
PaddleOCR GPU 版本性能测试
识别 PDF 文件并计时
"""
import time
import os
from paddleocr import PaddleOCR

# PDF 文件路径
PDF_PATH = r"D:\learn_code\JupyterProject\test_pdf.pdf"

def main():
    print("=" * 60)
    print("PaddleOCR GPU 版本性能测试")
    print("=" * 60)
    print(f"PDF 文件: {PDF_PATH}")
    print(f"设备: GPU")
    print("-" * 60)

    # 检查文件是否存在
    if not os.path.exists(PDF_PATH):
        print(f"❌ 错误: 文件不存在 - {PDF_PATH}")
        return

    # 初始化 OCR (GPU 版本)
    print("\n📦 初始化 PaddleOCR (GPU)...")
    init_start = time.time()

    # 如果去掉 ocr_version='PP-OCRv4', --就是用服务器级别的模型， use_doc_unwarping=False, 是为了还原弯曲
    ocr = PaddleOCR(
        ocr_version='PP-OCRv4',
        use_doc_unwarping=False,
        use_textline_orientation=True,
        lang='ch',
        device='gpu:0'  # 使用 GPU
    )

    init_time = time.time() - init_start
    print(f"✅ 初始化完成: {init_time:.2f} 秒")

    # 开始 OCR 识别
    print("\n🔍 开始 OCR 识别...")
    ocr_start = time.time()

    try:
        result = list(ocr.predict(PDF_PATH))
        ocr_time = time.time() - ocr_start

        # 统计结果
        total_pages = len(result)
        total_texts = 0
        all_texts = []

        for page_idx, page_result in enumerate(result, 1):
            if 'rec_texts' in page_result:
                texts = page_result['rec_texts']
                total_texts += len(texts)
                all_texts.extend(texts)

                print(f"  页面 {page_idx}: 识别到 {len(texts)} 个文本块")

        # 输出结果
        print("\n" + "=" * 60)
        print("📊 识别结果统计")
        print("=" * 60)
        print(f"总页数: {total_pages}")
        print(f"总文本块数: {total_texts}")
        print(f"OCR 识别时间: {ocr_time:.2f} 秒")
        print(f"平均每页: {ocr_time / total_pages:.2f} 秒" if total_pages > 0 else "N/A")
        print(f"初始化时间: {init_time:.2f} 秒")
        print(f"总耗时: {init_time + ocr_time:.2f} 秒")
        print("=" * 60)

        # 保存识别结果
        output_file = "ocr_gpu_result.txt"
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(f"PDF 文件: {PDF_PATH}\n")
            f.write(f"识别时间: {ocr_time:.2f} 秒\n")
            f.write(f"设备: GPU\n")
            f.write("=" * 60 + "\n\n")
            for i, text in enumerate(all_texts, 1):
                f.write(f"{i}. {text}\n")

        print(f"\n💾 识别结果已保存到: {output_file}")

        # 显示部分识别内容
        if all_texts:
            print("\n📝 识别内容预览 (前 10 条):")
            print("-" * 60)
            for i, text in enumerate(all_texts[:10], 1):
                print(f"{i}. {text}")
            if len(all_texts) > 10:
                print(f"... 还有 {len(all_texts) - 10} 条")
            print("-" * 60)

    except Exception as e:
        print(f"❌ OCR 识别失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
