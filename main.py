import os
import time
# import nexa

import nexaai;

from file_utils import (
    display_directory_tree,
    collect_file_paths,
    separate_files_by_type,
    read_file_data
)

from data_processing_common import (
    compute_operations,
    execute_operations,
    process_files_by_date,
    process_files_by_type,
)

from text_data_processing import (
    process_text_files
)

from image_data_processing import (
    process_image_files
)

from output_filter import filter_specific_output  # 导入上下文管理器
# from nexa.gguf import NexaVLMInference, NexaTextInference  # 导入模型类
from nexa_wrapper import NexaVLMInference, NexaTextInference


def ensure_nltk_data():
    """确保NLTK数据已下载,采用高效且静默的方式。"""
    import nltk
    nltk.download('stopwords', quiet=True)  # 下载停用词
    nltk.download('punkt', quiet=True)  # 下载分词工具
    nltk.download('wordnet', quiet=True)  # 下载词网数据


# 初始化模型变量
image_inference = None  # 图像推理模型
text_inference = None  # 文本推理模型


def initialize_models():
    """如果模型尚未初始化,则进行初始化。"""
    global image_inference, text_inference

    # 检查模型是否已初始化
    if image_inference is None or text_inference is None:
        # 定义模型路径
        model_path = "llava-v1.6-vicuna-7b:q4_0"  # 视觉语言模型路径
        model_path_text = "Llama3.2-3B-Instruct:q3_K_M"  # 文本模型路径

        # 使用输出过滤器上下文管理器,减少初始化时的冗余输出
        with filter_specific_output():
            pass
            # 初始化图像推理模型
        print("**----------------------------------------------**")
        image_inference = NexaVLMInference(
                model_path=model_path,
                local_path=None,  # 本地路径(若无则自动下载)
                stop_words=[],  # 停止词列表
                temperature=0.3,  # 温度参数(控制生成随机性)
                max_new_tokens=3000,  # 最大生成token数
                top_k=3,  # Top-K采样参数
                top_p=0.2,  # Top-P采样参数(核采样)
                profiling=False  # 性能分析开关
                # 如果上下文窗口不足,可添加: n_ctx=2048
            )

        print("**----------------------------------------------**")

        # 初始化文本推理模型
        text_inference = NexaTextInference(
                model_path=model_path_text,
                local_path=None,  # 本地路径(若无则自动下载)
                stop_words=[],  # 停止词列表
                temperature=0.5,  # 温度参数(稍高以增加多样性)
                max_new_tokens=3000,  # 最大生成token数
                top_k=3,  # Top-K采样参数
                top_p=0.3,  # Top-P采样参数
                profiling=False  # 性能分析开关
                # 如果上下文窗口不足,可添加: n_ctx=2048
            )

        # 输出初始化成功信息
        print("**----------------------------------------------**")
        print("**       图像推理模型已成功初始化              **")
        print("**       文本推理模型已成功初始化              **")
        print("**----------------------------------------------**")


def simulate_directory_tree(operations, base_path):
    """
    根据提议的操作模拟目录树结构

    参数:
        operations: 操作列表，每个操作包含目标路径等信息
        base_path: 基础路径

    返回:
        tree: 嵌套字典表示的目录树结构
    """
    tree = {}
    # 遍历所有操作
    for op in operations:
        # 获取相对于基础路径的相对路径
        rel_path = os.path.relpath(op['destination'], base_path)
        # 将路径分割为各个部分
        parts = rel_path.split(os.sep)
        # 从树的根节点开始
        current_level = tree
        # 遍历路径的每个部分，构建树结构
        for part in parts:
            if part not in current_level:
                current_level[part] = {}
            current_level = current_level[part]
    return tree


def print_simulated_tree(tree, prefix=''):
    """
    打印模拟的目录树结构

    参数:
        tree: 目录树字典
        prefix: 打印前缀，用于缩进和显示树形结构
    """
    # 为每个节点准备树形指示符（├── 或 └──）
    pointers = ['├── '] * (len(tree) - 1) + ['└── '] if tree else []
    # 遍历并打印每个节点
    for pointer, key in zip(pointers, tree):
        print(prefix + pointer + key)
        # 如果有子目录或文件，递归打印
        if tree[key]:
            # 根据当前节点是否为最后一个，选择不同的扩展符号
            extension = '│   ' if pointer == '├── ' else '    '
            print_simulated_tree(tree[key], prefix + extension)


def get_yes_no(prompt):
    """
    提示用户输入是/否响应

    参数:
        prompt: 提示信息

    返回:
        True: 用户选择是
        False: 用户选择否
    """
    return True
    while True:
        response = input(prompt).strip().lower()
        if response in ('yes', 'y', '是', 'y'):
            return True
        elif response in ('no', 'n', '否', 'n'):
            return False
        elif response == '/exit':
            print("正在退出程序...")
            exit()
        else:
            print("请输入 'yes'(是) 或 'no'(否)。如需退出，请输入 '/exit'。")


def get_mode_selection():
    """
    提示用户选择组织文件的模式

    返回:
        'content': 按内容组织
        'date': 按日期组织
        'type': 按类型组织
    """
    while True:
        print("=" * 50)
        print("请选择文件组织模式：")
        print("1. 按内容分类")
        print("2. 按日期分类")
        print("3. 按类型分类")
        print("=" * 50)
        response = input("请输入 1、2 或 3（输入 '/exit' 退出程序）: ").strip()

        if response == '/exit':
            print("正在退出程序...")
            exit()
        elif response == '1':
            print("已选择：按内容分类")
            return 'content'
        elif response == '2':
            print("已选择：按日期分类")
            return 'date'
        elif response == '3':
            print("已选择：按类型分类")
            return 'type'
        else:
            print("⚠ 无效的选择。请输入 1、2 或 3。如需退出，请输入 '/exit'。")
            print()


def main():
    # Ensure NLTK data is downloaded efficiently and quietly
    ensure_nltk_data()

    # Start with dry run set to True
    dry_run = True

    # Display silent mode explanation before asking
    print("-" * 50)
    print("**NOTE: Silent mode logs all outputs to a text file instead of displaying them in the terminal.")
    silent_mode = get_yes_no("Would you like to enable silent mode? (yes/no): ")
    if silent_mode:
        log_file = 'operation_log.txt'
    else:
        log_file = None

    while True:
        # Paths configuration
        if not silent_mode:
            print("-" * 50)

        # Get input and output paths once per directory
        input_path = input("Enter the path of the directory you want to organize: ").strip()
        while not os.path.exists(input_path):
            message = f"Input path {input_path} does not exist. Please enter a valid path."
            if silent_mode:
                with open(log_file, 'a') as f:
                    f.write(message + '\n')
            else:
                print(message)
            input_path = input("Enter the path of the directory you want to organize: ").strip()

        # Confirm successful input path
        message = f"Input path successfully uploaded: {input_path}"
        if silent_mode:
            with open(log_file, 'a') as f:
                f.write(message + '\n')
        else:
            print(message)
        if not silent_mode:
            print("-" * 50)

        # Default output path is a folder named "organized_folder" in the same directory as the input path
        output_path = input("Enter the path to store organized files and folders (press Enter to use 'organized_folder' in the input directory): ").strip()
        if not output_path:
            # Get the parent directory of the input path and append 'organized_folder'
            output_path = os.path.join(os.path.dirname(input_path), 'organized_folder')

        # Confirm successful output path
        message = f"Output path successfully set to: {output_path}"
        if silent_mode:
            with open(log_file, 'a') as f:
                f.write(message + '\n')
        else:
            print(message)
        if not silent_mode:
            print("-" * 50)

        # Start processing files
        start_time = time.time()
        file_paths = collect_file_paths(input_path)
        end_time = time.time()

        message = f"Time taken to load file paths: {end_time - start_time:.2f} seconds"
        if silent_mode:
            with open(log_file, 'a') as f:
                f.write(message + '\n')
        else:
            print(message)
        if not silent_mode:
            print("-" * 50)
            print("Directory tree before organizing:")
            display_directory_tree(input_path)

            print("*" * 50)

        # Loop for selecting sorting methods
        while True:
            mode = get_mode_selection()

            if mode == 'content':
                # Proceed with content mode
                # Initialize models once
                if not silent_mode:
                    print("Checking if the model is already downloaded. If not, downloading it now.")
                initialize_models()

                if not silent_mode:
                    print("*" * 50)
                    print("The file upload was successful. Processing may take a few minutes.")
                    print("*" * 50)

                # Prepare to collect link type statistics
                link_type_counts = {'hardlink': 0, 'symlink': 0}

                # Separate files by type
                image_files, text_files = separate_files_by_type(file_paths)

                # Prepare text tuples for processing
                text_tuples = []
                for fp in text_files:
                    # Use read_file_data to read the file content
                    text_content = read_file_data(fp)
                    if text_content is None:
                        message = f"Unsupported or unreadable text file format: {fp}"
                        if silent_mode:
                            with open(log_file, 'a') as f:
                                f.write(message + '\n')
                        else:
                            print(message)
                        continue  # Skip unsupported or unreadable files
                    text_tuples.append((fp, text_content))

                # Process files sequentially
                data_images = process_image_files(image_files, image_inference, text_inference, silent=silent_mode, log_file=log_file)
                data_texts = process_text_files(text_tuples, text_inference, silent=silent_mode, log_file=log_file)

                # Prepare for copying and renaming
                renamed_files = set()
                processed_files = set()

                # Combine all data
                all_data = data_images + data_texts

                # Compute the operations
                operations = compute_operations(
                    all_data,
                    output_path,
                    renamed_files,
                    processed_files
                )

            elif mode == 'date':
                # Process files by date
                operations = process_files_by_date(file_paths, output_path, dry_run=False, silent=silent_mode, log_file=log_file)
            elif mode == 'type':
                # Process files by type
                operations = process_files_by_type(file_paths, output_path, dry_run=False, silent=silent_mode, log_file=log_file)
            else:
                print("Invalid mode selected.")
                return

            # Simulate and display the proposed directory tree
            print("-" * 50)
            message = "Proposed directory structure:"
            if silent_mode:
                with open(log_file, 'a') as f:
                    f.write(message + '\n')
            else:
                print(message)
                print(os.path.abspath(output_path))
                simulated_tree = simulate_directory_tree(operations, output_path)
                print_simulated_tree(simulated_tree)
                print("-" * 50)

            # Ask user if they want to proceed
            proceed = get_yes_no("Would you like to proceed with these changes? (yes/no): ")
            if proceed:
                # Create the output directory now
                os.makedirs(output_path, exist_ok=True)

                # Perform the actual file operations
                message = "Performing file operations..."
                if silent_mode:
                    with open(log_file, 'a') as f:
                        f.write(message + '\n')
                else:
                    print(message)
                execute_operations(
                    operations,
                    dry_run=False,
                    silent=silent_mode,
                    log_file=log_file
                )

                message = "The files have been organized successfully."
                if silent_mode:
                    with open(log_file, 'a') as f:
                        f.write("-" * 50 + '\n' + message + '\n' + "-" * 50 + '\n')
                else:
                    print("-" * 50)
                    print(message)
                    print("-" * 50)
                break  # Exit the sorting method loop after successful operation
            else:
                # Ask if the user wants to try another sorting method
                another_sort = get_yes_no("Would you like to choose another sorting method? (yes/no): ")
                if another_sort:
                    continue  # Loop back to mode selection
                else:
                    print("Operation canceled by the user.")
                    break  # Exit the sorting method loop

        # Ask if the user wants to organize another directory
        another_directory = get_yes_no("Would you like to organize another directory? (yes/no): ")
        if not another_directory:
            break  # Exit the main loop

def main():
    # 确保高效且静默地下载NLTK数据
    ensure_nltk_data()

    # 默认开启试运行模式
    dry_run = True

    # 在询问前显示静默模式说明
    print("-" * 50)
    print("**注意: 静默模式会将所有输出记录到文本文件，而不是在终端显示。")
    silent_mode = get_yes_no("是否启用静默模式? (yes/no): ")
    if silent_mode:
        log_file = 'operation_log.txt'
    else:
        log_file = None

    while True:
        # 路径配置
        if not silent_mode:
            print("-" * 50)

        # 每个目录获取一次输入和输出路径
        input_path = "D:\\test_1\\train" #input("请输入要整理的目录路径: ").strip()
        message = f"输入路径设置成功: {input_path}"
        print(message)
        while not os.path.exists(input_path):
            message = f"输入路径 {input_path} 不存在。请输入有效路径。"
            message_en = f"Input path {input_path} does not exist. Please enter a valid path."
            if silent_mode:
                with open(log_file, 'a', encoding='utf-8') as f:
                    f.write(message + '\n')
                    f.write(message_en + '\n')
            else:
                print(message)
            input_path = "D:\\test_1\\train" #input("请输入要整理的目录路径: ").strip()
            message = f"输入路径设置成功: {input_path}"
            print(message)

        # 确认输入路径成功
        message = f"输入路径上传成功: {input_path}"
        message_en = f"Input path successfully uploaded: {input_path}"
        if silent_mode:
            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(message + '\n')
                f.write(message_en + '\n')
        else:
            print(message)
        if not silent_mode:
            print("-" * 50)

        # 默认输出路径为输入目录同级的"organized_folder"文件夹
        output_path = "D:\\test_1\\res" #input("请输入存储整理后文件和文件夹的路径 (按Enter键使用输入目录中的'organized_folder'): ").strip()
        message = f"输入路径设置成功: {output_path}"
        print(message)
        if not output_path:
            # 获取输入路径的父目录并添加'organized_folder'
            output_path = os.path.join(os.path.dirname(input_path), 'organized_folder')

        # 确认输出路径成功
        message = f"输出路径设置成功: {output_path}"
        message_en = f"Output path successfully set to: {output_path}"
        if silent_mode:
            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(message + '\n')
                f.write(message_en + '\n')
        else:
            print(message)
        if not silent_mode:
            print("-" * 50)

        # 开始处理文件
        start_time = time.time()
        file_paths = collect_file_paths(input_path)
        end_time = time.time()

        message = f"加载文件路径耗时: {end_time - start_time:.2f} 秒"
        message_en = f"Time taken to load file paths: {end_time - start_time:.2f} seconds"
        if silent_mode:
            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(message + '\n')
                f.write(message_en + '\n')
        else:
            print(message)
        if not silent_mode:
            print("-" * 50)
            print("整理前的目录树:")
            display_directory_tree(input_path)

            print("*" * 50)

        # 选择排序方法的循环
        while True:
            mode = get_mode_selection()
            # mode = 'content'

            if mode == 'content':
                # 使用内容模式
                # 初始化模型（仅一次）
                if not silent_mode:
                    print("检查模型是否已下载。如果未下载，现在开始下载。")
                initialize_models()

                if not silent_mode:
                    print("*" * 50)
                    print("文件上传成功。处理可能需要几分钟时间。")
                    print("*" * 50)

                # 准备收集链接类型统计
                link_type_counts = {'hardlink': 0, 'symlink': 0}

                # 按类型分离文件
                image_files, text_files = separate_files_by_type(file_paths)

                # 准备文本元组以供处理
                text_tuples = []
                for fp in text_files:
                    # 使用read_file_data读取文件内容
                    text_content = read_file_data(fp)
                    if text_content is None:
                        message = f"不支持或无法读取的文本文件格式: {fp}"
                        message_en = f"Unsupported or unreadable text file format: {fp}"
                        if silent_mode:
                            with open(log_file, 'a', encoding='utf-8') as f:
                                f.write(message + '\n')
                                f.write(message_en + '\n')
                        else:
                            print(message)
                        continue  # 跳过不支持或无法读取的文件
                    text_tuples.append((fp, text_content))

                # 按顺序处理文件
                data_images = process_image_files(image_files, image_inference, text_inference, silent=silent_mode, log_file=log_file)
                data_texts = process_text_files(text_tuples, text_inference, silent=silent_mode, log_file=log_file)

                # 准备复制和重命名
                renamed_files = set()
                processed_files = set()

                # 合并所有数据
                all_data = data_images + data_texts

                # 计算操作
                operations = compute_operations(
                    all_data,
                    output_path,
                    renamed_files,
                    processed_files
                )

            elif mode == 'date':
                # 按日期处理文件
                operations = process_files_by_date(file_paths, output_path, dry_run=False, silent=silent_mode, log_file=log_file)
            elif mode == 'type':
                # 按类型处理文件
                operations = process_files_by_type(file_paths, output_path, dry_run=False, silent=silent_mode, log_file=log_file)
            else:
                print("选择的模式无效。")
                return

            # 模拟并显示建议的目录树
            print("-" * 50)
            message = "建议的目录结构:"
            message_en = "Proposed directory structure:"
            if silent_mode:
                with open(log_file, 'a', encoding='utf-8') as f:
                    f.write(message + '\n')
                    f.write(message_en + '\n')
            else:
                print(message)
                print(os.path.abspath(output_path))
                simulated_tree = simulate_directory_tree(operations, output_path)
                print_simulated_tree(simulated_tree)
                print("-" * 50)

            # 询问用户是否继续
            proceed = get_yes_no("是否继续执行这些更改? (yes/no): ")
            if proceed:
                # 现在创建输出目录
                os.makedirs(output_path, exist_ok=True)

                # 执行实际的文件操作
                message = "正在执行文件操作..."
                message_en = "Performing file operations..."
                if silent_mode:
                    with open(log_file, 'a', encoding='utf-8') as f:
                        f.write(message + '\n')
                        f.write(message_en + '\n')
                else:
                    print(message)
                execute_operations(
                    operations,
                    dry_run=False,
                    silent=silent_mode,
                    log_file=log_file
                )

                message = "文件整理成功完成。"
                message_en = "The files have been organized successfully."
                if silent_mode:
                    with open(log_file, 'a', encoding='utf-8') as f:
                        f.write("-" * 50 + '\n' + message + '\n' + message_en + '\n' + "-" * 50 + '\n')
                else:
                    print("-" * 50)
                    print(message)
                    print("-" * 50)
                break  # 成功操作后退出排序方法循环
            else:
                # 询问用户是否尝试其他排序方法
                another_sort = get_yes_no("是否选择其他排序方法? (yes/no): ")
                if another_sort:
                    continue  # 循环回到模式选择
                else:
                    print("用户取消操作。")
                    break  # 退出排序方法循环

        # 询问用户是否整理另一个目录
        another_directory = get_yes_no("是否整理另一个目录? (yes/no): ")
        if not another_directory:
            break  # 退出主循环


if __name__ == '__main__':
    main()
