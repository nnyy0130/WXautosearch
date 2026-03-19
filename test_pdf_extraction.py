#!/usr/bin/env python3
"""测试PDF中文提取能力"""

import os
import sys
from pathlib import Path

# 测试pdfplumber
def test_pdfplumber(pdf_path):
    print("测试 pdfplumber 提取中文...")
    try:
        import pdfplumber
        with pdfplumber.open(pdf_path) as pdf:
            text = ''
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + '\n\n'
            print(f"pdfplumber 提取结果 (前500字符):\n{text[:500]}...")
            return text
    except ImportError:
        print("pdfplumber 未安装")
        return None
    except Exception as e:
        print(f"pdfplumber 提取失败: {e}")
        return None

# 测试PyPDF2
def test_pypdf2(pdf_path):
    print("\n测试 PyPDF2 提取中文...")
    try:
        import PyPDF2
        with open(pdf_path, 'rb') as f:
            reader = PyPDF2.PdfReader(f)
            text = ''
            for page_num in range(len(reader.pages)):
                page = reader.pages[page_num]
                page_text = page.extract_text()
                if page_text:
                    text += page_text + '\n\n'
            print(f"PyPDF2 提取结果 (前500字符):\n{text[:500]}...")
            return text
    except ImportError:
        print("PyPDF2 未安装")
        return None
    except Exception as e:
        print(f"PyPDF2 提取失败: {e}")
        return None

if __name__ == "__main__":
    # 检查是否提供了PDF文件路径
    if len(sys.argv) != 2:
        print("用法: python test_pdf_extraction.py <pdf文件路径>")
        sys.exit(1)
    
    pdf_path = sys.argv[1]
    if not Path(pdf_path).exists():
        print(f"文件不存在: {pdf_path}")
        sys.exit(1)
    
    print(f"测试文件: {pdf_path}")
    
    # 测试两种方法
    pdfplumber_text = test_pdfplumber(pdf_path)
    pypdf2_text = test_pypdf2(pdf_path)
    
    # 比较结果
    print("\n提取结果比较:")
    if pdfplumber_text:
        print(f"pdfplumber 成功提取 {len(pdfplumber_text)} 字符")
    if pypdf2_text:
        print(f"PyPDF2 成功提取 {len(pypdf2_text)} 字符")
    
    if pdfplumber_text or pypdf2_text:
        print("\n✓ 中文提取测试成功!")
    else:
        print("\n✗ 中文提取测试失败!")
