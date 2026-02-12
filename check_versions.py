"""
检查 PaddleOCR、PaddlePaddle、CUDA 版本
"""
import paddleocr
import paddle
import sys
import subprocess
import re

print("=" * 50)
print("环境版本信息")
print("=" * 50)

print(f"\nPython: {sys.version}")

try:
    print(f"PaddleOCR: {paddleocr.__version__}")
except:
    print("PaddleOCR: 无法获取版本")

try:
    print(f"PaddlePaddle: {paddle.__version__}")
except:
    print("PaddlePaddle: 无法获取版本")

try:
    cuda_available = paddle.is_compiled_with_cuda()
    print(f"CUDA 可用: {cuda_available}")

    if cuda_available:
        cuda_version = paddle.cuda.cuda_version()
        print(f"CUDA 版本: {cuda_version}")

        # 获取 GPU 信息
        gpu_count = paddle.cuda.device_count()
        print(f"GPU 数量: {gpu_count}")

        for i in range(gpu_count):
            gpu_name = paddle.cuda.get_device_name(i)
            print(f"GPU {i}: {gpu_name}")

            # 获取显存信息
            props = paddle.cuda.get_device_properties(i)
            total_memory = props.total / (1024 ** 3)  # 转换为 GB
            print(f"  显存: {total_memory:.2f} GB")
except Exception as e:
    print(f"CUDA 信息获取失败: {e}")

# 检查 nvidia-smi
print("\n" + "=" * 50)
print("NVIDIA 驱动信息")
print("=" * 50)
try:
    result = subprocess.run(['nvidia-smi'], capture_output=True, text=True, encoding='utf-8')
    if result.returncode == 0:
        # 解析驱动版本和 CUDA 版本
        lines = result.stdout.split('\n')
        for line in lines:
            if 'Driver Version' in line:
                # 提取驱动版本
                driver_match = re.search(r'Driver Version:\s*([\d.]+)', line)
                if driver_match:
                    print(f"驱动版本: {driver_match.group(1)}")
            if 'CUDA Version' in line:
                # 提取 CUDA 版本
                cuda_match = re.search(r'CUDA Version:\s*([\d.]+)', line)
                if cuda_match:
                    print(f"CUDA Runtime: {cuda_match.group(1)}")
    else:
        print("nvidia-smi 执行失败")
except FileNotFoundError:
    print("nvidia-smi 未找到（可能未安装 NVIDIA 驱动）")
except Exception as e:
    print(f"获取 NVIDIA 信息失败: {e}")

print("=" * 50)
