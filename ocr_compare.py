"""
PaddleOCR GPU vs CPU 性能对比测试
"""
import subprocess
import time
import json
import os

PDF_PATH = r"D:\learn_code\JupyterProject\test_pdf.pdf"

def run_benchmark(device):
    """运行指定设备的基准测试"""
    print(f"\n{'='*60}")
    print(f"开始 {device.upper()} 版本测试...")
    print(f"{'='*60}")

    script_name = f"ocr_{device}_benchmark.py"
    start_time = time.time()

    try:
        result = subprocess.run(
            ['python', script_name],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='ignore'
        )

        elapsed = time.time() - start_time

        return {
            'device': device.upper(),
            'success': result.returncode == 0,
            'elapsed_time': elapsed,
            'stdout': result.stdout,
            'stderr': result.stderr
        }
    except Exception as e:
        return {
            'device': device.upper(),
            'success': False,
            'elapsed_time': time.time() - start_time,
            'error': str(e)
        }

def parse_output(output):
    """解析输出，提取关键信息"""
    lines = output.split('\n')
    info = {
        'total_pages': 0,
        'total_texts': 0,
        'ocr_time': 0,
        'init_time': 0,
        'total_time': 0
    }

    for line in lines:
        if '总页数:' in line:
            info['total_pages'] = int(line.split(':')[-1].strip())
        elif '总文本块数:' in line:
            info['total_texts'] = int(line.split(':')[-1].strip())
        elif 'OCR 识别时间:' in line:
            info['ocr_time'] = float(line.split(':')[-1].replace('秒', '').strip())
        elif '初始化时间:' in line:
            info['init_time'] = float(line.split(':')[-1].replace('秒', '').strip())
        elif '总耗时:' in line:
            info['total_time'] = float(line.split(':')[-1].replace('秒', '').strip())

    return info

def main():
    print("=" * 60)
    print("PaddleOCR GPU vs CPU 性能对比测试")
    print("=" * 60)
    print(f"PDF 文件: {PDF_PATH}")
    print(f"开始时间: {time.strftime('%Y-%m-%d %H:%M:%S')}")

    # 运行 GPU 测试
    gpu_result = run_benchmark('gpu')

    # 等待一下
    time.sleep(2)

    # 运行 CPU 测试
    cpu_result = run_benchmark('cpu')

    # 解析结果
    print("\n" + "=" * 60)
    print("📊 性能对比报告")
    print("=" * 60)

    gpu_info = parse_output(gpu_result['stdout']) if gpu_result['success'] else {}
    cpu_info = parse_output(cpu_result['stdout']) if cpu_result['success'] else {}

    # 打印对比结果
    print(f"\n{'指标':<20} {'GPU':<15} {'CPU':<15} {'差异'}")
    print("-" * 60)

    if gpu_info and cpu_info:
        total_pages = gpu_info.get('total_pages', 0)
        total_texts = gpu_info.get('total_texts', 0)

        print(f"{'总页数':<20} {total_pages:<15} {cpu_info.get('total_pages', 0):<15}")
        print(f"{'总文本块数':<20} {total_texts:<15} {cpu_info.get('total_texts', 0):<15}")
        print(f"{'初始化时间(秒)':<20} {gpu_info['init_time']:<15.2f} {cpu_info['init_time']:<15.2f}")

        gpu_ocr = gpu_info['ocr_time']
        cpu_ocr = cpu_info['ocr_time']
        speedup = cpu_ocr / gpu_ocr if gpu_ocr > 0 else 0

        print(f"{'OCR 识别时间(秒)':<20} {gpu_ocr:<15.2f} {cpu_ocr:<15.2f} {cpu_ocr/gpu_ocr:.2f}x")

        gpu_total = gpu_info['total_time']
        cpu_total = cpu_info['total_time']

        print(f"{'总耗时(秒)':<20} {gpu_total:<15.2f} {cpu_total:<15.2f} {cpu_total/gpu_total:.2f}x")
        print(f"{'平均每页(秒)':<20} {gpu_ocr/total_pages if total_pages > 0 else 0:<15.2f} {cpu_ocr/total_pages if total_pages > 0 else 0:<15.2f}")

        # 结论
        print("\n" + "=" * 60)
        print("📈 性能结论")
        print("=" * 60)
        print(f"GPU 比 CPU 快 {speedup:.2f} 倍")
        print(f"GPU 节省时间 {cpu_ocr - gpu_ocr:.2f} 秒")

        if speedup > 5:
            print("✅ GPU 加速效果显著！")
        elif speedup > 2:
            print("✅ GPU 有明显加速效果")
        elif speedup > 1:
            print("⚠️  GPU 加速效果一般")
        else:
            print("⚠️  GPU 未发挥优势，可能需要检查配置")

    else:
        print("❌ 测试失败，无法生成对比")
        if not gpu_result['success']:
            print(f"GPU 错误: {gpu_result.get('error', 'Unknown')}")
        if not cpu_result['success']:
            print(f"CPU 错误: {cpu_result.get('error', 'Unknown')}")

    print("=" * 60)

    # 保存对比报告
    report = {
        'pdf_path': PDF_PATH,
        'test_time': time.strftime('%Y-%m-%d %H:%M:%S'),
        'gpu': gpu_info,
        'cpu': cpu_info,
        'speedup': cpu_info.get('ocr_time', 0) / gpu_info.get('ocr_time', 1) if gpu_info.get('ocr_time', 0) > 0 else 0
    }

    with open('ocr_compare_report.json', 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(f"\n💾 对比报告已保存到: ocr_compare_report.json")

if __name__ == "__main__":
    main()
