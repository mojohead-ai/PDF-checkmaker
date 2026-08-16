#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Преобразование .md в .docx с сохранением форматирования.
"""

from docx import Document
from docx.shared import Pt
import os


def md_to_docx(md_path: str, docx_path: str) -> bool:
    """
    Преобразует .md файл в .docx с сохранением:
    - # и ## -> Heading 1 / Heading 2
    - обычный текст -> Paragraph
    - ``` код -> Paragraph с шрифтом Consolas, размер 10
    """
    try:
        # Читаем файл
        with open(md_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        doc = Document()
        
        in_code_block = False
        
        for line in lines:
            # Обработка блоков кода
            if line.strip().startswith('```'):
                if not in_code_block:
                    # Начало блока кода
                    in_code_block = True
                    continue
                else:
                    # Конец блока кода
                    in_code_block = False
                    continue
            
            if in_code_block:
                # Блок кода: paragraph с моноширинным шрифтом
                para = doc.add_paragraph()
                run = para.add_run(line.rstrip('\n'))
                font = run.font
                font.name = 'Consolas'
                font.size = Pt(10)
            else:
                # Заголовки
                if line.startswith('### '):
                    # ### ->Normal (без заголовка, т.к. в шаблоне только # и ##)
                    para = doc.add_paragraph(line[4:].rstrip('\n'))
                elif line.startswith('## '):
                    doc.add_heading(line[3:].rstrip('\n'), level=2)
                elif line.startswith('# '):
                    doc.add_heading(line[2:].rstrip('\n'), level=1)
                else:
                    # Обычный текст
                    para = doc.add_paragraph(line.rstrip('\n'))
        
        # Сохраняем
        doc.save(docx_path)
        return True
        
    except Exception as e:
        print(f"Ошибка: {e}")
        return False


if __name__ == "__main__":
    md_path = r"C:\Users\timet\Yandex.Disk\Workspace_1\1. Educational processes\portfolio-1\PDF-checkmaker\prompt_invoice_pdf.md"
    docx_path = r"C:\Users\timet\Yandex.Disk\Workspace_1\1. Educational processes\portfolio-1\PDF-checkmaker\prompt_invoice_pdf.docx"
    
    print(f"Конвертация {os.path.basename(md_path)} в .docx...")
    
    if md_to_docx(md_path, docx_path):
        size = os.path.getsize(docx_path)
        print(f"Файл создан: {docx_path}")
        print(f"Размер: {size} байт")
    else:
        print("СТОП: ошибка создания .docx")
