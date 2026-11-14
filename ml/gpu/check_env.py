"""Print what this machine can do, so the right model size is chosen. Run first: python gpu/check_env.py"""
import importlib
import platform
import shutil
import subprocess
import sys

print("python", sys.version.split()[0], "|", platform.platform())
for pkg in ("torch", "torchvision", "transformers", "accelerate", "bitsandbytes", "sklearn", "pandas", "numpy", "PIL", "httpx", "joblib"):
    try:
        m = importlib.import_module(pkg)
        print(f"  {pkg:13} {getattr(m, '__version__', 'ok')}")
    except Exception as e:  # noqa: BLE001
        print(f"  {pkg:13} MISSING ({type(e).__name__})")
if shutil.which("nvidia-smi"):
    print(subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total,memory.used,driver_version", "--format=csv"], capture_output=True, text=True).stdout)
else:
    print("nvidia-smi not found (no NVIDIA driver visible)")
try:
    import torch
    print("torch.cuda.is_available():", torch.cuda.is_available())
    if torch.cuda.is_available():
        for i in range(torch.cuda.device_count()):
            p = torch.cuda.get_device_properties(i)
            print(f"  gpu{i}: {p.name}, {p.total_memory / 2**30:.1f} GB, bf16={torch.cuda.is_bf16_supported()}")
        gb = torch.cuda.get_device_properties(0).total_memory / 2**30
        print("suggestion:", "Qwen/Qwen2.5-VL-7B-Instruct (bf16)" if gb >= 20 else
              "Qwen/Qwen2.5-VL-7B-Instruct with --load-4bit, or Qwen/Qwen2.5-VL-3B-Instruct" if gb >= 10 else
              "Qwen/Qwen2.5-VL-3B-Instruct with --load-4bit")
except ImportError:
    print("torch not installed yet")
print("disk free (GB):", round(shutil.disk_usage('.').free / 2**30, 1))
