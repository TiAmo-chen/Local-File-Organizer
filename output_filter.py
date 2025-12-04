# output_filter.py

import sys
import contextlib


@contextlib.contextmanager
def filter_specific_output():
    """
    一个上下文管理器，用于过滤特定的不需要的输出。

    使用方法:
        with filter_specific_output():
            print("这段输出会被过滤掉")
        print("这段输出会正常显示")
    """
    # 存储原始的标准输出流
    original_stdout = sys.stdout

    print("【过滤器】开始过滤输出...", file=sys.stderr)  # 使用stderr输出日志，避免被过滤

    # 创建一个虚拟的类文件对象，丢弃所有写入操作
    class DummyFile:
        """虚拟文件对象，用于丢弃输出"""

        def write(self, x):
            """忽略所有写入内容"""
            pass

        def flush(self):
            """忽略刷新操作"""
            pass

    # 将标准输出重定向到虚拟文件对象
    sys.stdout = DummyFile()

    try:
        # 执行被包裹的代码块
        yield
    finally:
        # 恢复原始的标准输出流
        sys.stdout = original_stdout
        print("【过滤器】输出过滤结束，已恢复正常输出", file=sys.stderr)


# 使用示例
if __name__ == "__main__":
    print("这是正常输出 - 1")

    with filter_specific_output():
        print("这段输出会被过滤掉")
        print("这段也会被过滤掉")

    print("这是正常输出 - 2")
