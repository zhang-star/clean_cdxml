#!/usr/bin/python
# -*- coding: UTF-8 -*-

import re
import os
from pathlib import Path
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext


class CDXMLCleanerApp:
    def __init__(self, root):
        self.log_text = None
        self.lbl_output = None
        self.lbl_input = None
        self.root = root
        self.root.title("CDXML清理工具（windows版）")
        self.root.geometry("650x800")
        self.root.resizable(True, True)
        # 存储路径变量
        self.input_files = []
        self.input_folder = ''
        self.output_dir = ''

        # 正则表达式 匹配自闭合的 annotation 和成对的 annotation
        self.pattern_self_closing = re.compile(r'<annotation\b.*?/>', re.DOTALL | re.IGNORECASE)
        self.pattern_paired = re.compile(r'<annotation\b.*?</annotation>', re.DOTALL | re.IGNORECASE)

        self.create_widgets()

    def create_widgets(self):
        # 输入区
        input_frame = tk.Frame(self.root, relief="solid", bd=1, pady=5)
        input_frame.pack(fill=tk.X, padx=10)

        tk.Label(input_frame, text='1.选择输入文件或文件夹：', font=('微软雅黑', 10, 'bold')).pack(anchor=tk.W, padx=10)

        self.lbl_input = tk.Label(input_frame, text="未选择任何文件或文件夹", fg='gray', anchor="w")
        self.lbl_input.pack(fill=tk.X, pady=2, padx=10)

        tk.Button(
            input_frame,
            text="选择文件（可多选）",
            command=self.select_files,
            width=20
        ).pack(side=tk.LEFT, padx=(10, 10))

        tk.Button(
            input_frame,
            text="选择整个文件夹",
            command=self.select_folder,
            width=20
        ).pack(side=tk.LEFT)

        # 输出区
        output_frame = tk.Frame(self.root, pady=5, relief="solid", bd=1)
        output_frame.pack(fill=tk.X, padx=10, pady=2)

        tk.Label(output_frame, text="2.选择输出目录：", font=("微软雅黑", 10, "bold")).pack(anchor=tk.W, padx=10)

        self.lbl_output = tk.Label(output_frame, text="未选择输出目录", fg="gray", anchor="w", padx=10)
        self.lbl_output.pack(fill=tk.X, pady=2)

        tk.Button(
            output_frame,
            text="选择输出目录",
            command=self.select_output,
            width=20
        ).pack(side=tk.LEFT, padx=10)

        # 操作区
        action_frame = tk.Frame(self.root, relief="solid", bd=1, pady=10)
        action_frame.pack(fill=tk.X, padx=10)

        tk.Button(
            action_frame,
            text="开始清理",
            bg="#4CAF50",
            fg="white",
            font=("微软雅黑", 10, "bold"),
            command=self.start_cleaning, width=15, height=2
        ).pack(side=tk.LEFT)

        tk.Button(
            action_frame,
            text="清空日志",
            command=self.clear_log,
            width=10
        ).pack(side=tk.RIGHT)
        
        # 日志区
        frame_logs = tk.Frame(self.root, relief="solid", bd=1, pady=5)
        frame_logs.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        tk.Label(frame_logs, text="3. 处理日志:", font=("微软雅黑", 10, "bold")).pack(anchor=tk.W)

        self.log_text = scrolledtext.ScrolledText(frame_logs, wrap=tk.WORD, font=("Consolas", 9), state=tk.DISABLED)
        self.log_text.pack(fill=tk.BOTH, expand=True)

    def select_files(self):
        files = filedialog.askopenfilenames(
            title='选择CDXML文件',
            filetypes=[("CDXML files", "*.cdxml")]
        )
        if files:
            self.input_files = list(files)
            self.input_folder = ""  # 清空文件夹路径
            self.lbl_input.config(text=f"已选择{len(self.input_files)}个文件作为输入。", fg="black")
            self.log(f"已选择{len(self.input_files)}个文件作为输入。")

    def select_folder(self):
        folder = filedialog.askdirectory(title="选择包含CDXML文件的文件夹")
        if folder:
            cdxml_files = list(Path(folder).glob("*.cdxml"))  # 检查文件夹里有没有cdxml文件
            if not cdxml_files:
                messagebox.showwarning("警告", "选择的文件夹中没有找到cdxml文件")
                return

            self.input_folder = folder
            self.input_files = []
            self.lbl_input.config(text=f"已选择文件夹{folder}：包含{len(cdxml_files)}个cdxml文件", fg="black")
            self.log(f"已选择文件夹{folder}：包含{len(cdxml_files)}个cdxml文件")

    def select_output(self):
        folder = filedialog.askdirectory(title="选择输出目录")
        if folder:
            self.output_dir = folder
            self.lbl_output.config(text=f"输出目录设置为:{folder}", fg="black")
            self.log(f"输出目录设置为:{folder}")

    def start_cleaning(self):
        # 检查输入
        if not self.input_files and not self.input_folder:
            messagebox.showerror("错误", "请先选择要清理的文件或文件夹!")
            return

        # 检查输出
        if not self.output_dir:
            messagebox.showerror("错误", "请先选择输出的文件夹!")
            return

        # 准备处理
        self.log("处理中，请稍后...")

        # 使用多线程，防止界面卡死
        thread = threading.Thread(target=self.clean_process, daemon=True)
        thread.start()

    def clean_process(self):
        # 整理需要处理的文件列表
        files_to_process = []
        if self.input_files:
            files_to_process = [Path(f) for f in self.input_files]
        elif self.input_folder:
            files_to_process = list(Path(self.input_folder).glob("*.cdxml"))

        total = len(files_to_process)
        success_count = 0

        os.makedirs(self.output_dir, exist_ok=True)

        for file_path in files_to_process:
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()

                # 核心清理动作：把匹配到的标签替换为空字符
                cleaned_content = self.pattern_self_closing.sub('', content)
                cleaned_content = self.pattern_paired.sub('', cleaned_content)

                # 构建输出路径
                out_file = Path(self.output_dir) / (f'clean_{file_path.name}')

                with open(out_file, 'w', encoding='utf-8', errors='ignore') as f:
                    f.write(cleaned_content)

                success_count += 1
                self.log(f"成功：{file_path.name} -> {out_file.name}")

            except Exception as e:
                self.log(f"失败：处理{file_path.name}时出错 -> {str(e)}")

        self.log(f"处理完成！共成功清理{success_count} / {total} 个文件。")
        messagebox.showinfo("完成", f"处理完成！共成功清理{success_count} / {total} 个文件。\n\n保存至{self.output_dir}")

    def log(self, message):

        def _update():
            self.log_text.config(state=tk.NORMAL)
            self.log_text.insert(tk.END, message + "\n")
            self.log_text.see(tk.END)   # 自动滚动到底部
            self.log_text.config(state=tk.DISABLED)

        # 使用after方法确保在主线进程更新UI
        self.root.after(0, _update())

    def clear_log(self):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state=tk.DISABLED)


if __name__ == '__main__':
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except:
        pass

    root = tk.Tk()
    app = CDXMLCleanerApp(root)
    root.mainloop()
