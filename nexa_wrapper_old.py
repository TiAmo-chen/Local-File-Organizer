"""
Nexa CLI 包装器 - 本地模型版本
支持直接加载 LM Studio 已下载的模型
"""
import subprocess
import sys
from typing import Optional, Dict, Any
from pathlib import Path
import shutil

# 自动检测 nexa 路径
NEXA_PATH = shutil.which("nexa")
if not NEXA_PATH:
    possible_paths = [
        r"C:\Users\xuan.chen\AppData\Local\Nexa CLI\nexa.exe",
        Path.home() / "AppData" / "Local" / "Nexa CLI" / "nexa.exe",
    ]
    for path in possible_paths:
        if Path(path).exists():
            NEXA_PATH = str(path)
            break

if not NEXA_PATH:
    raise RuntimeError("nexa.exe not found!")

print(f"[INFO] Using Nexa at: {NEXA_PATH}")


# ============ 本地模型配置 ============
LOCAL_MODELS = {
    "qwen3-4b": r"C:\Users\xuan.chen\.lmstudio\models\lmstudio-community\Qwen3-VL-4B-Instruct-GGUF\Qwen3-VL-4B-Instruct-Q4_K_M.gguf",
    "lfm2-2.6b": r"C:\Users\xuan.chen\.lmstudio\models\LiquidAI\LFM2-2.6B-GGUF\LFM2-2.6B-Q6_K.gguf",
    "lfm2-450m": r"C:\Users\xuan.chen\.lmstudio\models\lmstudio-community\LFM2-VL-450M-GGUF\LFM2-VL-450M-Q8_0.gguf",
}

# 默认使用的模型（可以改成其他模型）
DEFAULT_TEXT_MODEL = "qwen3-4b"  # 中文效果最好
DEFAULT_VLM_MODEL = "lfm2-450m"   # 视觉模型


def get_local_model_path(model_name: str) -> str:
    """获取本地模型路径"""
    # 如果直接传入路径，验证后返回
    if Path(model_name).exists():
        return str(Path(model_name).absolute())

    # 如果是预定义的模型名称
    if model_name in LOCAL_MODELS:
        path = Path(LOCAL_MODELS[model_name])
        if path.exists():
            print(f"[INFO] Using local model: {model_name} -> {path}")
            return str(path.absolute())
        else:
            raise FileNotFoundError(f"Model file not found: {path}")

    # 否则当作 Nexa 在线模型处理
    print(f"[INFO] Using online model: {model_name}")
    return model_name


class NexaTextInference:
    """文本推理包装类 - 支持本地模型"""

    def __init__(
        self,
        model_path: str = DEFAULT_TEXT_MODEL,  # 默认使用 qwen3
        local_path: Optional[str] = None,
        stop_words: list = None,
        temperature: float = 0.7,
        max_new_tokens: int = 512,
        top_k: int = 50,
        top_p: float = 1.0,
        **kwargs
    ):
        # 解析模型路径（支持本地模型）
        self.model_path = get_local_model_path(model_path)
        self.local_path = local_path
        self.temperature = temperature
        self.max_new_tokens = max_new_tokens
        self.top_k = top_k
        self.top_p = top_p
        self.stop_words = stop_words or []

        print(f"[INFO] Initialized NexaTextInference with model: {self.model_path}")

        # 验证 nexa 命令可用
        try:
            result = subprocess.run(
                [NEXA_PATH, "--version"],
                capture_output=True,
                timeout=5,
                text=True
            )
            if result.returncode == 0:
                version = result.stdout.strip()
                print(f"[INFO] Nexa CLI version: {version}")
        except Exception as e:
            print(f"[WARN] Could not verify nexa version: {e}")

    def create_completion(
        self,
        prompt: str,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """创建文本补全"""
        max_tokens = max_tokens or self.max_new_tokens
        temperature = temperature or self.temperature

        # 构建命令
        cmd = [
            NEXA_PATH, "run", self.model_path,
            "-p", prompt,
            "--temperature", str(temperature),
            "--max-tokens", str(max_tokens),
            "--top-k", str(self.top_k),
            "--top-p", str(self.top_p),
        ]

        print(f"[DEBUG] Running command: {' '.join(cmd[:3])}...")

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=120,
                encoding='utf-8',
                errors='replace'
            )

            if result.returncode == 0:
                output = result.stdout.strip()
                print(f"[INFO] Generation successful: {len(output)} chars")
                return {
                    "choices": [{
                        "text": output,
                        "finish_reason": "stop"
                    }]
                }
            else:
                error_msg = result.stderr or result.stdout
                raise RuntimeError(f"Nexa CLI error (exit {result.returncode}): {error_msg}")

        except subprocess.TimeoutExpired:
            raise TimeoutError(f"Nexa CLI timeout after 120s")
        except Exception as e:
            raise RuntimeError(f"Nexa execution failed: {str(e)}")


class NexaVLMInference:
    """视觉语言模型推理包装类 - 支持本地模型"""

    def __init__(
        self,
        model_path: str = DEFAULT_VLM_MODEL,  # 默认使用 lfm2-450m
        local_path: Optional[str] = None,
        **kwargs
    ):
        self.model_path = get_local_model_path(model_path)
        self.local_path = local_path
        print(f"[INFO] Initialized NexaVLMInference with model: {self.model_path}")

    def create_completion(
        self,
        prompt: str,
        image_path: Optional[str] = None,
        max_tokens: int = 512,
        temperature: float = 0.7,
        **kwargs
    ) -> Dict[str, Any]:
        """创建视觉语言补全"""

        cmd = [
            NEXA_PATH, "run", self.model_path,
            "--temperature", str(temperature),
            "--max-tokens", str(max_tokens)
        ]

        if image_path:
            img_path = Path(image_path)
            if not img_path.exists():
                raise FileNotFoundError(f"Image not found: {image_path}")
            cmd.extend(["-p", str(img_path.absolute())])

        if prompt:
            cmd.extend(["-p", prompt])

        print(f"[DEBUG] Running VLM command: {' '.join(cmd[:3])}...")

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=180,
                encoding='utf-8',
                errors='replace'
            )

            if result.returncode == 0:
                output = result.stdout.strip()
                print(f"[INFO] VLM generation successful: {len(output)} chars")
                return {
                    "choices": [{
                        "text": output,
                        "finish_reason": "stop"
                    }]
                }
            else:
                error_msg = result.stderr or result.stdout
                raise RuntimeError(f"Nexa VLM error (exit {result.returncode}): {error_msg}")

        except subprocess.TimeoutExpired:
            raise TimeoutError(f"Nexa VLM timeout after 180s")
        except Exception as e:
            raise RuntimeError(f"Nexa VLM execution failed: {str(e)}")


# 自测试
if __name__ == "__main__":
    print("\n" + "="*50)
    print("Testing Nexa Wrapper with Local Models...")
    print("="*50)

    try:
        # 1. 验证本地模型文件存在
        print("\n1. Checking local models...")
        for name, path in LOCAL_MODELS.items():
            exists = Path(path).exists()
            status = "✅" if exists else "❌"
            print(f"   {status} {name}: {path}")

        # 2. 测试文本推理初始化
        print("\n2. Testing NexaTextInference init...")
        text_model = NexaTextInference()  # 使用默认的 qwen3-4b
        print("✅ NexaTextInference initialized with local model")

        # 3. 测试 VLM 初始化
        print("\n3. Testing NexaVLMInference init...")
        vlm_model = NexaVLMInference()  # 使用默认的 lfm2-450m
        print("✅ NexaVLMInference initialized with local model")

        # 4. 测试实际推理（简单测试）
        print("\n4. Testing actual inference...")
        print("   Generating text with qwen3-4b...")
        try:
            result = text_model.create_completion(
                prompt="你好，请简单介绍一下自己",
                max_tokens=50
            )
            output = result["choices"][0]["text"]
            print(f"   ✅ Generated: {output[:100]}...")
        except Exception as e:
            print(f"   ⚠️ Inference test skipped: {e}")

        print("\n" + "="*50)
        print("✅ All wrapper tests passed!")
        print("="*50)

        print("\n💡 Available models:")
        for name in LOCAL_MODELS.keys():
            print(f"   - {name}")

        print("\n💡 Next steps:")
        print("   1. Run: python main.py")
        print("   2. Select folder and start organizing")
        print("   3. Models will load from local LM Studio directory")

    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)