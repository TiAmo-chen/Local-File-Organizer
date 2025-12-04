import os
import re
import shutil
from PIL import Image
import pytesseract
import fitz  # PyMuPDF
import docx
import pandas as pd  # 导入pandas用于读取Excel和CSV文件
from pptx import Presentation  # 导入Presentation用于处理PPT文件


def read_text_file(file_path):
    """从文本文件中读取文本内容"""
    max_chars = 3000  # 限制处理时间
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
            text = file.read(max_chars)
        return text
    except Exception as e:
        print(f"读取文本文件 {file_path} 时出错: {e}")
        return None


def read_docx_file(file_path):
    """从.docx或.doc文件中读取文本内容"""
    try:
        doc = docx.Document(file_path)
        full_text = [para.text for para in doc.paragraphs]
        return '\n'.join(full_text)
    except Exception as e:
        print(f"读取Word文件 {file_path} 时出错: {e}")
        return None


def read_pdf_file(file_path):
    """从PDF文件中读取文本内容"""
    try:
        doc = fitz.open(file_path)
        # 只读取前几页以加快处理速度
        num_pages_to_read = 3  # 可根据需要调整
        full_text = []
        for page_num in range(min(num_pages_to_read, len(doc))):
            page = doc.load_page(page_num)
            full_text.append(page.get_text())
        pdf_content = '\n'.join(full_text)
        return pdf_content
    except Exception as e:
        print(f"读取PDF文件 {file_path} 时出错: {e}")
        return None


def read_spreadsheet_file(file_path):
    """从Excel或CSV文件中读取文本内容"""
    try:
        if file_path.lower().endswith('.csv'):
            df = pd.read_csv(file_path)
        else:
            df = pd.read_excel(file_path)
        text = df.to_string()
        return text
    except Exception as e:
        print(f"读取表格文件 {file_path} 时出错: {e}")
        return None


def read_ppt_file(file_path):
    """从PowerPoint文件中读取文本内容"""
    try:
        prs = Presentation(file_path)
        full_text = []
        for slide in prs.slides:
            for shape in slide.shapes:
                if hasattr(shape, "text"):
                    full_text.append(shape.text)
        return '\n'.join(full_text)
    except Exception as e:
        print(f"读取PowerPoint文件 {file_path} 时出错: {e}")
        return None


def read_file_data(file_path):
    """根据文件扩展名读取文件内容"""
    ext = os.path.splitext(file_path.lower())[1]
    if ext in ['.txt', '.md']:
        return read_text_file(file_path)
    elif ext in ['.docx', '.doc']:
        return read_docx_file(file_path)
    elif ext == '.pdf':
        return read_pdf_file(file_path)
    elif ext in ['.xls', '.xlsx', '.csv']:
        return read_spreadsheet_file(file_path)
    elif ext in ['.ppt', '.pptx']:
        return read_ppt_file(file_path)
    else:
        return None  # 不支持的文件类型


def display_directory_tree(path):
    """以类似'tree'命令的格式显示目录树结构，包含完整路径"""

    def tree(dir_path, prefix=''):
        # 获取目录内容并排序，排除隐藏文件
        contents = sorted([c for c in os.listdir(dir_path) if not c.startswith('.')])
        # 为每个项目生成树形指示符
        pointers = ['├── '] * (len(contents) - 1) + ['└── '] if contents else []
        for pointer, name in zip(pointers, contents):
            full_path = os.path.join(dir_path, name)
            print(prefix + pointer + name)
            # 如果是目录，递归显示其内容
            if os.path.isdir(full_path):
                extension = '│   ' if pointer == '├── ' else '    '
                tree(full_path, prefix + extension)

    # 判断路径是目录还是文件
    if os.path.isdir(path):
        print(os.path.abspath(path))
        tree(path)
    else:
        print(os.path.abspath(path))


def collect_file_paths(base_path):
    """从基础目录或单个文件收集所有文件路径，排除隐藏文件"""
    if os.path.isfile(base_path):
        # 如果是单个文件，直接返回
        return [base_path]
    else:
        # 如果是目录，遍历所有文件
        file_paths = []
        for root, _, files in os.walk(base_path):
            for file in files:
                if not file.startswith('.'):  # 排除隐藏文件
                    file_paths.append(os.path.join(root, file))
        return file_paths


def separate_files_by_type(file_paths):
    """根据文件扩展名将文件分为图片文件和文本文件"""
    # 支持的图片格式
    image_extensions = ('.png', '.jpg', '.jpeg', '.gif', '.bmp', '.tiff')
    # 支持的文本文件格式
    text_extensions = ('.txt', '.docx', '.doc', '.pdf', '.md', '.xls', '.xlsx', '.ppt', '.pptx', '.csv')

    # 筛选图片文件
    image_files = [fp for fp in file_paths if os.path.splitext(fp.lower())[1] in image_extensions]
    # 筛选文本文件
    text_files = [fp for fp in file_paths if os.path.splitext(fp.lower())[1] in text_extensions]

    return image_files, text_files  # 返回两个列表

# TODO: 待添加电子书格式支持: '.mobi', '.azw', '.azw3', '.epub',
