"""
LM Studio 包装器 - 通过 OpenAI 兼容 API 调用本地模型
支持文本生成和视觉语言模型
"""
import requests
import time
import sys
import base64
from typing import Optional, Dict, Any
from pathlib import Path

# LM Studio 服务器地址
LM_STUDIO_URL = "http://127.0.0.1:1234"

# 默认模型名称（实际模型由 LM Studio 加载决定）
DEFAULT_TEXT_MODEL = "qwen3-4b"  # 仅用于日志显示
DEFAULT_VLM_MODEL = "lfm2-450m"


class NexaTextInference:
    """
    文本推理包装类 - 调用 LM Studio API

    该类用于与本地运行的 LM Studio 服务器进行交互，
    执行文本生成和推理任务。
    """

    def __init__(
            self,
            model_path: str = DEFAULT_TEXT_MODEL,
            local_path: Optional[str] = None,
            stop_words: list = None,
            temperature: float = 0.7,
            max_new_tokens: int = 512,
            top_k: int = 50,
            top_p: float = 1.0,
            **kwargs
    ):
        """
        初始化文本推理客户端

        参数:
            model_path: 模型路径或名称
            local_path: 本地模型路径（可选）
            stop_words: 停止词列表
            temperature: 温度参数，控制生成文本的随机性（0-1）
            max_new_tokens: 最大生成token数量
            top_k: Top-K采样参数
            top_p: Top-P（核采样）参数
        """
        self.base_url = LM_STUDIO_URL
        self.model_name = model_path  # LM Studio 会自动使用已加载的模型
        self.temperature = temperature
        self.max_new_tokens = max_new_tokens
        self.top_k = top_k
        self.top_p = top_p
        self.stop_words = stop_words or []

        # 英文日志
        print(f"[INFO] Initializing LM Studio client at {self.base_url}")
        # 中文日志
        print(f"[INFO] 正在初始化 LM Studio 客户端，地址: {self.base_url}")

        # 等待服务器就绪
        self._wait_for_server()

        # 获取当前加载的模型
        self._get_loaded_model()

    def _wait_for_server(self, timeout=10):
        """
        等待 LM Studio 服务器启动

        参数:
            timeout: 超时时间（秒）

        异常:
            RuntimeError: 如果服务器在超时时间内未响应
        """
        # 英文日志
        print("[INFO] Checking LM Studio server...")
        # 中文日志
        print("[INFO] 正在检查 LM Studio 服务器状态...")

        start_time = time.time()

        while time.time() - start_time < timeout:
            try:
                response = requests.get(
                    f"{self.base_url}/v1/models",
                    timeout=2
                )
                if response.status_code == 200:
                    # 英文日志
                    print("[INFO] ✅ LM Studio server is running!")
                    # 中文日志
                    print("[INFO] ✅ LM Studio 服务器运行正常!")
                    return
            except requests.exceptions.RequestException:
                # 等待1秒后重试
                time.sleep(1)

        # 服务器未响应，抛出异常
        raise RuntimeError(
            "❌ LM Studio server not responding!\n"
            "Please:\n"
            "  1. Open LM Studio\n"
            "  2. Click 'Local Server' tab\n"
            "  3. Load a model and click 'Start Server'\n"
            "  4. Wait for 'Server running at http://localhost:1234'\n"
            "\n"
            "❌ LM Studio 服务器未响应!\n"
            "请按以下步骤操作:\n"
            "  1. 打开 LM Studio 应用程序\n"
            "  2. 点击 'Local Server'（本地服务器）标签页\n"
            "  3. 加载一个模型并点击 'Start Server'（启动服务器）\n"
            "  4. 等待显示 'Server running at http://localhost:1234'（服务器运行于...）"
        )

    def _get_loaded_model(self):
        """
        获取当前在 LM Studio 中加载的模型信息

        该方法查询服务器以获取可用模��列表，
        并更新当前使用的模型名称。
        """
        try:
            # 英文日志
            print("[INFO] Fetching loaded model information...")
            # 中文日志
            print("[INFO] 正在获取已加载的模型信息...")

            response = requests.get(
                f"{self.base_url}/v1/models",
                timeout=5
            )

            if response.status_code == 200:
                models = response.json().get('data', [])
                if models:
                    # 使用第一个可用模型
                    self.model_name = models[0].get('id', self.model_name)
                    # 英文日志
                    print(f"[INFO] Using model: {self.model_name}")
                    # 中文日志
                    print(f"[INFO] 使用模型: {self.model_name}")
                else:
                    # 英文警告
                    print("[WARNING] No models loaded in LM Studio!")
                    # 中文警告
                    print("[警告] LM Studio 中没有加载任何模型!")
            else:
                # 英文警告
                print(f"[WARNING] Failed to fetch models. Status code: {response.status_code}")
                # 中文警告
                print(f"[警告] 获取模型列表失败。状态码: {response.status_code}")

        except requests.exceptions.RequestException as e:
            # 英文错误
            print(f"[ERROR] Error fetching model info: {e}")
            # 中文错误
            print(f"[ERROR] 获取模型信息时出错: {e}")

    def create_chat_completion(self, messages: list, **kwargs):
        """
        创建聊天补全请求

        参数:
            messages: 消息列表，格式为 [{"role": "user/assistant", "content": "..."}]
            **kwargs: 其他可选参数

        返回:
            API响应对象
        """
        # 英文日志
        print("[INFO] Creating chat completion request...")
        # 中文日志
        print("[INFO] 正在创建聊天补全请求...")

        try:
            response = requests.post(
                f"{self.base_url}/v1/chat/completions",
                json={
                    "model": self.model_name,
                    "messages": messages,
                    "temperature": kwargs.get("temperature", self.temperature),
                    "max_tokens": kwargs.get("max_tokens", self.max_new_tokens),
                    "top_p": kwargs.get("top_p", self.top_p),
                    "stop": self.stop_words,
                },
                timeout=60
            )

            if response.status_code == 200:
                # 英文日志
                print("[INFO] ✅ Chat completion successful!")
                # 中文日志
                print("[INFO] ✅ 聊天补全成功!")
                return response.json()
            else:
                # 英文错误
                print(f"[ERROR] Request failed with status code: {response.status_code}")
                # 中文错误
                print(f"[ERROR] 请求失败，状态码: {response.status_code}")
                print(f"[错误详情] Response: {response.text}")
                return None

        except requests.exceptions.RequestException as e:
            # 英文错误
            print(f"[ERROR] Request exception: {e}")
            # 中文错误
            print(f"[ERROR] 请求异常: {e}")
            return None

    def create_completion(self, prompt: str, **kwargs):
        """
        创建文本补全请求（非聊天模式）
        参数:
            prompt: 输入提示文本
            **kwargs: 其他可选参数
        返回:
            API响应对象
        """

        # 中文日志
        print("[INFO] 正在创建文本补全请求...")

        try:
            response = requests.post(
                f"{self.base_url}/v1/completions",
                json={
                    "model": self.model_name,
                    "prompt": prompt,
                    "temperature": kwargs.get("temperature", self.temperature),
                    "max_tokens": kwargs.get("max_tokens", self.max_new_tokens),
                    "top_p": kwargs.get("top_p", self.top_p),
                    "top_k": kwargs.get("top_k", self.top_k),
                    # "stop": ["\n", "摘要", "Summary"],  # 明确停止词
                    "frequency_penalty": 1.3,  # 强力防止重复
                    # "stop": self.stop_words,
                },
                timeout=120
            )

            if response.status_code == 200:

                # 中文日志
                print("[INFO] ✅ 文本补全成功!")
                return response.json()
            else:

                # 中文错误
                print(f"[ERROR] 请求失败，状态码: {response.status_code}")
                print(f"[错误详情] Response: {response.text}")
                return None

        except requests.exceptions.RequestException as e:
            # 中文错误
            print(f"[ERROR] 请求异常: {e}")
            return None


def _get_loaded_model(self):
    """获取当前加载的模型信息"""
    try:
        # 向 LM Studio 发送请求获取模型列表
        response = requests.get(
            f"{self.base_url}/v1/models",
            timeout=5
        )
        response.raise_for_status()
        models = response.json().get("data", [])

        if models:
            # 获取第一个已加载的模型ID
            loaded_model = models[0]["id"]
            print(f"[INFO] 已加载模型: {loaded_model}")
            self.model_name = loaded_model
        else:
            print("[警告] LM Studio 中没有加载任何模型")

    except Exception as e:
        print(f"[警告] 无法获取模型信息: {e}")


def create_completion(
        self,
        prompt: str,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        **kwargs
) -> Dict[str, Any]:
    """
    创建文本补全

    参数:
        prompt: 输入提示文本
        max_tokens: 最大生成token数
        temperature: 温度参数，控制生成文本的随机性
        **kwargs: 其他可选参数

    返回:
        包含生成文本的字典
    """
    # 使用传入参数或默认值
    max_tokens = max_tokens or self.max_new_tokens
    temperature = temperature or self.temperature

    print(f"[调试] 开始生成文本 (最大tokens={max_tokens}, 温度={temperature})...")

    try:
        # 向 LM Studio 发送补全请求
        response = requests.post(
            f"{self.base_url}/v1/completions",
            json={
                "model": self.model_name,  # 模型名称
                "prompt": prompt,  # 输入提示
                "max_tokens": max_tokens,  # 最大生成长度
                "temperature": temperature,  # 温度参数
                "top_p": self.top_p,  # 核采样参数
                "stop": self.stop_words if self.stop_words else None,  # 停止词
            },
            timeout=600  # 超时时间设为600秒
        )
        response.raise_for_status()

        # 解析返回结果
        result = response.json()
        output = result["choices"][0]["text"]

        print(f"[INFO] ✅ 生成成功: {len(output)} 个字符")

        return {
            "choices": [{
                "text": output,
                "finish_reason": result["choices"][0].get("finish_reason", "stop")
            }]
        }

    except requests.exceptions.Timeout:
        # 请求超时异常
        raise TimeoutError("LM Studio 请求超时 (超过600秒)")
    except requests.exceptions.RequestException as e:
        # 其他请求异常
        raise RuntimeError(f"LM Studio API 错误: {str(e)}")


class NexaVLMInference:
    """
    视觉语言模型推理包装类 - 调用 LM Studio API

    功能说明：
    - 与 LM Studio 本地服务器通信
    - 支持图像+文本的多模态输入
    - 自动检测服务器状态和已加载模型
    """

    def __init__(
            self,
            model_path: str = DEFAULT_VLM_MODEL,
            local_path: Optional[str] = None,
            **kwargs
    ):
        """
        初始化 VLM 推理客户端

        参数:
            model_path: 模型路径标识（默认使用预设模型）
            local_path: 本地模型路径（可选）
            **kwargs: 其他配置参数
        """
        self.base_url = LM_STUDIO_URL
        self.model_name = model_path

        print(f"[INFO] 正在初始化 LM Studio VLM 客户端，地址：{self.base_url}")
        self._wait_for_server()
        self._get_loaded_model()

    def _wait_for_server(self, timeout=10):
        """
        等待 LM Studio 服务器启动

        参数:
            timeout: 超时时间（秒），默认 10 秒

        异常:
            RuntimeError: 服务器在超时时间内未响应
        """
        print("[INFO] 正在检查 LM Studio VLM 服务器状态...")
        start_time = time.time()

        while time.time() - start_time < timeout:
            try:
                response = requests.get(
                    f"{self.base_url}/v1/models",
                    timeout=2
                )
                if response.status_code == 200:
                    print("[INFO] ✅ LM Studio VLM 服务器运行正常！")
                    return
            except requests.exceptions.RequestException:
                time.sleep(1)

        raise RuntimeError("❌ LM Studio VLM 服务器无响应，请检查是否已启动！")

    def _get_loaded_model(self):
        """
        获取当前加载的模型信息

        说明:
            从 LM Studio 服务器获取已加载模型列表
            并更新 self.model_name 为实际加载的模型
        """
        try:
            response = requests.get(
                f"{self.base_url}/v1/models",
                timeout=5
            )
            response.raise_for_status()
            models = response.json().get("data", [])

            if models:
                loaded_model = models[0]["id"]
                print(f"[INFO] 已加载的 VLM 模型：{loaded_model}")
                self.model_name = loaded_model
            else:
                print("[警告] 未检测到已加载的模型")

        except Exception as e:
            print(f"[警告] 无法获取 VLM 模型信息：{e}")

    def create_completion(
            self,
            prompt: str,
            image_path: Optional[str] = None,
            max_tokens: int = 512,
            temperature: float = 0.7,
            **kwargs
    ) -> Dict[str, Any]:
        """
        创建视觉语言补全（多模态推理）

        参数:
            prompt: 文本提示词
            image_path: 图像文件路径（可选）
            max_tokens: 生成的最大 token 数量
            temperature: 采样温度（0.0-1.0，越高越随机）
            **kwargs: 其他 API 参数

        返回:
            Dict: 包含生成结果的字典
            {
                "choices": [{
                    "text": "生成的文本内容",
                    "finish_reason": "stop"
                }]
            }

        异常:
            FileNotFoundError: 图像文件不存在
            TimeoutError: 请求超时
            RuntimeError: API 请求错误
        """

        # 准备消息内容（支持多模态输入）
        content = []

        # 添加图像（如果提供）
        if image_path:
            img_path = Path(image_path)
            if not img_path.exists():
                raise FileNotFoundError(f"图像文件未找到：{image_path}")

            # 读取图像并转换为 base64 编码
            with open(img_path, "rb") as f:
                image_data = base64.b64encode(f.read()).decode('utf-8')

            content.append({
                "type": "image_url",
                "image_url": {
                    "url": f"data:image/jpeg;base64,{image_data}"
                }
            })
            print(f"[调试] 已添加图像输入：{img_path.name}")

        # 添加文本提示
        content.append({
            "type": "text",
            "text": prompt
        })

        print(f"[调试] 正在生成 VLM 响应（最大 tokens={max_tokens}，温度={temperature}）...")

        try:
            # 调用 LM Studio Chat Completions API
            response = requests.post(
                f"{self.base_url}/v1/chat/completions",
                json={
                    "model": self.model_name,
                    "messages": [
                        {
                            "role": "user",
                            "content": content
                        }
                    ],
                    "max_tokens": max_tokens,
                    "temperature": temperature,
                },
                timeout=180  # 3分钟超时
            )
            response.raise_for_status()

            # 解析响应结果
            result = response.json()
            output = result["choices"][0]["message"]["content"]

            print(f"[INFO] ✅ VLM 生成成功：输出 {len(output)} 个字符")

            # 返回统一格式
            return {
                "choices": [{
                    "text": output,
                    "finish_reason": result["choices"][0].get("finish_reason", "stop")
                }]
            }

        except requests.exceptions.Timeout:
            raise TimeoutError("LM Studio VLM 请求超时（超过 180 秒），请检查模型响应速度")
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"LM Studio VLM API 错误：{str(e)}")

# ============ 自测试 ============
if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("测试 LM Studio 包装器")
    print("=" * 60)

    try:
        # 测试 1：文本推理初始化
        print("\n1️⃣ 测试文本推理模型初始化...")
        text_model = NexaTextInference()
        print("✅ 文本推理模型初始化成功\n")

        # 测试 2：实际文本生成
        print("2️⃣ 测试文本生成功能...")
        result = text_model.create_completion(
            prompt="你好，请用一句话介绍你自己",
            max_tokens=50
        )
        output = result["choices"][0]["text"]
        print(f"✅ 生成的文本: {output}\n")

        # 测试 3：VLM 初始化
        print("3️⃣ 测试视觉语言模型(VLM)初始化...")
        vlm_model = NexaVLMInference()
        print("✅ 视觉语言模型初始化成功\n")

        print("=" * 60)
        print("✅ 所有测试通过!")
        print("=" * 60)

        print("\n💡 下一步操作:")
        print("  1. 保持 LM Studio 服务器运行")
        print("  2. 运行命令: python main.py")
        print("  3. 选择文件夹并开始整理文件")
        print("\n📌 注意: 请在 LM Studio 中加载合适的模型:")
        print("  - 文本模型: Qwen3-VL-4B 或类似模型")
        print("  - 视觉模型: LFM2-VL-450M 或类似模型")

    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback

        traceback.print_exc()

        print("\n🔧 故障排查步骤:")
        print("  1. 打开 LM Studio 应用")
        print("  2. 进入 'Local Server'(本地服务器) 标签页")
        print("  3. 加载一个模型 (例如: Qwen3-VL-4B)")
        print("  4. 点击 'Start Server'(启动服务器) 按钮")
        print("  5. 等待提示 'Server running at http://localhost:1234'")
        print("  6. 再次运行此测试脚本")

        sys.exit(1)