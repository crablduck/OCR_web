# PaddleOCR 安装配置完整教程

> 本教程基于实际安装经验，详细记录了 PaddleOCR 在 Windows 环境下的安装过程、版本兼容性问题及解决方案。

## 目录

- [环境要求](#环境要求)
- [推荐配置](#推荐配置)
- [安装步骤](#安装步骤)
- [验证安装](#验证安装)
- [使用示例](#使用示例)
- [常见问题](#常见问题)
- [版本兼容性说明](#版本兼容性说明)

---

## 环境要求

### 硬件要求

| 组件 | 最低要求 | 推荐配置 |
|------|----------|----------|
| 操作系统 | Windows 10/11 | Windows 11 |
| GPU | NVIDIA GPU (Compute Capability 7.0+) | RTX 3060 或更高 |
| 显存 | 4 GB | 8 GB 或更多 |
| 内存 | 8 GB | 16 GB 或更多 |
| 硬盘 | 10 GB 可用空间 | SSD |

### 软件要求

| 软件 | 版本要求 |
|------|----------|
| Python | 3.9 / 3.10 / 3.11 / 3.12 |
| Conda | 最新版本 |
| CUDA 驱动 | 11.8 或更高 |

---

## 推荐配置

### 经过测试的稳定版本组合

```
PaddleOCR:        3.4.0
PaddlePaddle-GPU: 3.2.0
CUDA 运行时:      11.8 (通过 pip 自动安装)
```

### 环境信息

```
Conda 环境:       ocr (或自定义名称)
Python:           3.10
GPU:              NVIDIA GeForce RTX 3060 Ti (8GB)
驱动 CUDA:         12.9 (向下兼容)
```

---

## 安装步骤

### 第一步：创建 Conda 环境

```bash
# 创建名为 ocr 的 conda 环境，使用 Python 3.10
conda create -n ocr python=3.10 -y

# 激活环境
conda activate ocr
```

### 第二步：安装 PaddleOCR 完整版

```bash
# 安装包含所有功能的 PaddleOCR
pip install "paddleocr[all]"
```

**安装内容：**
- PaddleOCR 3.4.0
- PaddleX 3.4.1
- 所有 OCR 相关依赖（opencv, shapely, pyclipper 等）
- 文档处理工具（pdf, docx 等）

### 第三步：安装 PaddlePaddle GPU 版本

**⚠️ 重要：请使用 3.2.0 版本，不要使用 3.3.0！**

```bash
# 安装 PaddlePaddle 3.2.0 + CUDA 11.8
python -m pip install paddlepaddle-gpu==3.2.0 -i https://www.paddlepaddle.org.cn/packages/stable/cu118/
```

**下载信息：**
- 主包大小：约 650 MB
- 总下载量：约 2.7 GB（含所有依赖）
- 安装时间：约 5-10 分钟

---

## 验证安装

### 验证脚本

创建 `verify_install.py` 文件：

```python
# verify_install.py
print("=" * 50)
print("PaddleOCR 环境验证")
print("=" * 50)

# 1. 验证 PaddleOCR
try:
    import paddleocr
    print(f"✅ PaddleOCR 版本: {paddleocr.__version__}")
except ImportError as e:
    print(f"❌ PaddleOCR 导入失败: {e}")

# 2. 验证 PaddlePaddle
try:
    import paddle
    print(f"✅ PaddlePaddle 版本: {paddle.__version__}")
    print(f"✅ CUDA 可用: {paddle.is_compiled_with_cuda()}")
    print(f"✅ GPU 数量: {paddle.device.cuda.device_count()}")
except ImportError as e:
    print(f"❌ PaddlePaddle 导入失败: {e}")
except Exception as e:
    print(f"⚠️  GPU 检测警告: {e}")

# 3. 验证 CUDA
try:
    import paddle
    if paddle.is_compiled_with_cuda():
        gpu = paddle.device.cuda.device_count()
        for i in range(gpu):
            props = paddle.device.cuda.get_device_properties(i)
            print(f"✅ GPU {i}: {props.name}")
            print(f"   显存: {props.total_memory / 1024**3:.1f} GB")
except Exception as e:
    print(f"⚠️  CUDA 详细信息获取失败: {e}")

print("=" * 50)
```

### 运行验证

```bash
python verify_install.py
```

**预期输出：**

```
==================================================
PaddleOCR 环境验证
==================================================
✅ PaddleOCR 版本: 3.4.0
✅ PaddlePaddle 版本: 3.2.0
✅ CUDA 可用: True
✅ GPU 数量: 1
✅ GPU 0: NVIDIA GeForce RTX 3060 Ti
   显存: 8.0 GB
==================================================
```

---

## 使用示例

### 基础 OCR 识别

```python
from paddleocr import PaddleOCR

# 初始化 OCR
ocr = PaddleOCR(
    use_textline_orientation=True,  # 启用文本方向检测
    lang='ch',                       # 中文模型
    device='gpu:0'                   # 使用 GPU
)

# 识别图片
result = ocr.predict('image.jpg')

# 打印结果
for res in result:
    if 'rec_texts' in res:
        for text in res['rec_texts']:
            print(text)
```

### 命令行使用

```bash
# 基础用法
paddleocr ocr -i image.jpg --device gpu:0

# 保存结果
paddleocr ocr -i image.jpg --save_path ./output --device gpu:0

# 指定版本
paddleocr ocr -i image.jpg --ocr_version PP-OCRv4 --device gpu:0
```

### 处理 URL 图片

```bash
paddleocr ocr -i https://example.com/image.jpg --device gpu:0
```

---

## 常见问题

### 问题 1：AttributeError: 'AnalysisConfig' object has no attribute 'set_optimization_level'

**原因：** PaddleOCR 与 PaddlePaddle 版本不兼容

**解决方案：**
```bash
# 卸载当前版本
pip uninstall paddlepaddle-gpu -y

# 安装兼容版本
python -m pip install paddlepaddle-gpu==3.2.0 -i https://www.paddlepaddle.org.cn/packages/stable/cu118/
```

### 问题 2：NotImplementedError: ConvertPirAttribute2RuntimeAttribute not support

**原因：** PaddlePaddle 3.3.0 存在 oneDNN PIR 转换 bug

**解决方案：** 降级到 3.2.0（同问题 1）

### 问题 3：GPU 不可用

**检查步骤：**

1. 检查驱动版本：
```bash
nvidia-smi
```

2. 验证 CUDA：
```python
import paddle
print(paddle.is_compiled_with_cuda())
```

3. 如果输出为 `False`，重新安装 GPU 版本

### 问题 4：模型下载失败

**解决方案：**

1. 设置环境变量跳过检查：
```bash
set PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK=True
```

2. 或手动下载模型到：
```
C:\Users\{用户名}\.paddlex\official_models\
```

### 问题 5：中文乱码

**解决方案：**

```python
import sys
import io

# 设置输出编码
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
```

---

## 版本兼容性说明

### ❌ 不兼容的版本组合

| PaddleOCR | PaddlePaddle | 问题 |
|-----------|--------------|------|
| 3.4.0 | 2.6.2 | set_optimization_level 方法不存在 |
| 3.4.0 | 3.3.0 | oneDNN PIR 转换 bug |

### ✅ 推荐的版本组合

| PaddleOCR | PaddlePaddle | CUDA | 状态 |
|-----------|--------------|------|------|
| 3.4.0 | 3.2.0 | 11.8 | ✅ 稳定 |
| 3.4.0 | 3.1.0 | 11.8 | ✅ 可用 |
| 3.0.2 | 3.0.0 | 11.8 | ✅ 可用 |

### CUDA 版本选择

| 驱动 CUDA | 推荐 Paddle CUDA | 安装命令 |
|-----------|------------------|----------|
| 12.x | 11.8 | `cu118/` |
| 11.8 | 11.8 | `cu118/` |
| 11.2 | 11.8 | `cu118/` |

---

## 附录

### A. 清理临时文件

安装过程中可能残留临时文件：

```bash
# Windows 手动删除
C:\Users\{用户名}\.conda\envs\ocr\Lib\site-packages\google\~rotobuf
C:\Users\{用户名}\.conda\envs\ocr\Lib\site-packages\~addle
```

### B. 完全卸载

```bash
# 激活环境
conda activate ocr

# 卸载所有相关包
pip uninstall paddleocr paddlex paddlepaddle-gpu -y

# 删除环境
conda deactivate
conda env remove -n ocr -y
```

### C. 参考链接

- [PaddleOCR 官方文档](https://github.com/PaddlePaddle/PaddleOCR)
- [PaddlePaddle 安装文档](https://www.paddlepaddle.org.cn/documentation/docs/zh/install/index_cn.html)
- [版本兼容性讨论](https://blog.csdn.net/gitblog_01402/article/details/150482427)

---

**更新日期：** 2026-02-05
**测试环境：** Windows 11 + RTX 3060 Ti + CUDA 12.9
**适用版本：** PaddleOCR 3.4.0 + PaddlePaddle 3.2.0
