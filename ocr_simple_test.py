"""
最简化的 PaddleOCR GPU 测试
"""
import time
from paddleocr import PaddleOCR

print("初始化 OCR (最简配置)...")

init_start = time.time()
ocr = PaddleOCR(
    use_gpu=True,
    lang='ch',
    show_log=False
)
init_time = time.time() - init_start
print(f"初始化时间: {init_time:.2f} 秒")

# 测试图片
img_path = r"D:\learn_code\JupyterProject\general_ocr_002.png"

print(f"\n识别图片: {img_path}")
ocr_start = time.time()

result = ocr.ocr(img_path, cls=False)

ocr_time = time.time() - ocr_start
print(f"OCR 时间: {ocr_time:.3f} 秒")

if result and result[0]:
    print(f"识别到 {len(result[0])} 个文本块")
