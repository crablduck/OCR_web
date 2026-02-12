from paddleocr import PaddleOCR
import urllib.request
import os

# 下载测试图片
img_url = "https://paddle-model-ecology.bj.bcebos.com/paddlex/imgs/demo_image/general_ocr_002.png"
img_path = "general_ocr_002.png"

if not os.path.exists(img_path):
    print(f"正在下载测试图片: {img_url}")
    urllib.request.urlretrieve(img_url, img_path)
    print("下载完成")

# 初始化 OCR（使用 PP-OCRv5，默认）
print("\n初始化 PaddleOCR (PP-OCRv5) - 使用 CPU 模式...")
ocr = PaddleOCR(
    use_textline_orientation=True,
    lang='ch',
    device='cpu'  # 使用 CPU 避开兼容性问题
)

# 执行 OCR 识别
print(f"\n正在识别图片: {img_path}")
result = ocr.predict(img_path)

# 打印识别结果
print("\n" + "="*50)
print("识别结果：")
print("="*50)

# 处理结果
for idx, res in enumerate(result, 1):
    # res 是一个字典，包含识别结果
    if 'rec_texts' in res:
        texts = res['rec_texts']
        scores = res.get('rec_scores', [])
        for i, text in enumerate(texts):
            conf = scores[i] if i < len(scores) else 0
            print(f"{idx + i}. {text} (置信度: {conf:.4f})")
    else:
        print(f"{idx}. {res}")

print("="*50)
