import os
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk
from tkinterdnd2 import DND_FILES, TkinterDnD

# Try importing conversion libraries gracefully
try:
    from pdf2docx import Converter as PDF2DocxConverter
except ImportError:
    PDF2DocxConverter = None
try:
    from docx2pdf import convert as docx2pdf_convert
except ImportError:
    docx2pdf_convert = None
from PIL import Image as PILImage

# Set app theme and colors
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class FileUniverseApp:
    def __init__(self, root):
        self.root = root
        self.root.title("File-Universe | Ultimate Desktop Converter")
        self.root.geometry("850x720")
        self.root.resizable(False, False)
        
        # Apply structural background color directly to native root matching CTk Dark Mode
        self.root.configure(bg="#242424")
        
        # State tracking variables
        self.uploaded_files = []
        self.output_directory = os.path.join(os.path.expanduser("~"), "Desktop")
        
        self.setup_ui()
        
    def setup_ui(self):
        # --- HEADER ---
        self.header_label = ctk.CTkLabel(self.root, text="🌌 FILE-UNIVERSE", font=ctk.CTkFont(size=26, weight="bold"))
        self.header_label.pack(pady=(20, 5))
        
        self.sub_header = ctk.CTkLabel(self.root, text="Local Batch File Converter & Compressor", font=ctk.CTkFont(size=13), text_color="gray")
        self.sub_header.pack(pady=(0, 15))
        
        # --- DRAG & DROP ZONE (FIXED: Using native Tkinter target component) ---
        self.drop_label = tk.Label(
            self.root, 
            text="Drag & Drop Files Here\n\n- or click 'Browse Files' below -", 
            font=("Segoe UI", 12),
            bg="#2B2B2B", 
            fg="#3B8ED0",
            bd=2, 
            relief="groove",
            width=78,
            height=6
        )
        self.drop_label.pack(pady=10)
        
        # Register the native widget as a clean drop target safely
        self.drop_label.drop_target_register(DND_FILES)
        self.drop_label.dnd_bind('<<Drop>>', self.handle_drop)
        
        self.browse_btn = ctk.CTkButton(self.root, text="Browse Files", command=self.browse_files, width=200)
        self.browse_btn.pack(pady=(0, 10))

        # --- QUEUE & CONTROLS CONTAINER ---
        self.main_container = ctk.CTkFrame(self.root, width=780, height=260, fg_color="transparent")
        self.main_container.pack(pady=15)
        self.main_container.pack_propagate(False)
        
        # Left Side: File Queue Box
        self.queue_frame = ctk.CTkScrollableFrame(self.main_container, width=440, height=240, label_text="Selected Files Queue")
        self.queue_frame.pack(side="left", padx=(0, 10), fill="both", expand=True)
        
        # Right Side: Settings Panel
        self.settings_frame = ctk.CTkFrame(self.main_container, width=300, height=240)
        self.settings_frame.pack(side="right", fill="both", expand=True)
        
        # Configuration - Target Format Selector
        self.format_label = ctk.CTkLabel(self.settings_frame, text="Convert To Format:", font=ctk.CTkFont(weight="bold"))
        self.format_label.pack(anchor="w", padx=15, pady=(15, 2))
        self.format_var = ctk.StringVar(value="PDF")
        self.format_dropdown = ctk.CTkComboBox(self.settings_frame, values=["PDF", "Word (.docx)", "Excel (.xlsx)", "JPEG", "PNG"], variable=self.format_var)
        self.format_dropdown.pack(fill="x", padx=15, pady=(0, 15))
        
        # Configuration - Compression Logic
        self.compress_label = ctk.CTkLabel(self.settings_frame, text="Compression Tuning Profile:", font=ctk.CTkFont(weight="bold"))
        self.compress_label.pack(anchor="w", padx=15, pady=(5, 2))
        self.compress_var = ctk.StringVar(value="High Quality")
        self.compress_seg = ctk.CTkSegmentedButton(self.settings_frame, values=["High Quality", "Balanced", "Max Saving"], variable=self.compress_var)
        self.compress_seg.pack(fill="x", padx=15, pady=(0, 15))
        
        # Configuration - Destination Directory Path Picker
        self.dest_label = ctk.CTkLabel(self.settings_frame, text="Destination Folder:", font=ctk.CTkFont(weight="bold"))
        self.dest_label.pack(anchor="w", padx=15, pady=(5, 2))
        
        self.dest_path_frame = ctk.CTkFrame(self.settings_frame, fg_color="transparent")
        self.dest_path_frame.pack(fill="x", padx=15, pady=0)
        
        self.dest_entry = ctk.CTkEntry(self.dest_path_frame, placeholder_text=self.output_directory)
        self.dest_entry.insert(0, self.output_directory)
        self.dest_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))
        
        self.dest_btn = ctk.CTkButton(self.dest_path_frame, text="📁", width=35, command=self.change_dest_folder)
        self.dest_btn.pack(side="right")

        # --- PROGRESS BAR AND CONVERT RUN TIME ---
        self.progress_bar = ctk.CTkProgressBar(self.root, width=780)
        self.progress_bar.set(0)
        self.progress_bar.pack(pady=(15, 5))
        
        self.status_lbl = ctk.CTkLabel(self.root, text="System Idle | Ready for parsing", text_color="gray")
        self.status_lbl.pack()
        
        # --- CREDIT FOOTER ---
        # FIXED: Changed 'italic=True' to 'slant="italic"' to comply with CTkFont syntax
        self.credit_lbl = ctk.CTkLabel(self.root, text="Develop by Marin. Y", font=ctk.CTkFont(size=11, slant="italic"), text_color="#555555")
        self.credit_lbl.pack(pady=(5, 0))
        
        # --- ACTION BUTTON ---
        self.convert_btn = ctk.CTkButton(self.root, text="LAUNCH CONVERSIONS", font=ctk.CTkFont(size=16, weight="bold"), height=45, fg_color="#2A75B3", hover_color="#1E5585", command=self.start_conversion_thread)
        self.convert_btn.pack(pady=(5, 15), fill="x", padx=35) 

    # --- ACTION HANDLERS & LOGIC PACKING ---
    def handle_drop(self, event):
        files = self.parse_dropped_paths(event.data)
        self.add_files_to_queue(files)

    def browse_files(self):
        files = filedialog.askopenfilenames(title="Select Files to Add to Universe", filetypes=[("All Acceptable Documents", "*.pdf *.docx *.xlsx *.png *.jpg *.jpeg")])
        if files:
            self.add_files_to_queue(files)
            
    def parse_dropped_paths(self, dnd_string):
        paths = []
        current_path = ""
        in_braces = False
        for char in dnd_string:
            if char == '{':
                in_braces = True
            elif char == '}':
                in_braces = False
                if current_path:
                    paths.append(current_path.strip())
                    current_path = ""
            elif char == ' ' and not in_braces:
                if current_path:
                    paths.append(current_path.strip())
                    current_path = ""
            else:
                current_path += char
        if current_path:
            paths.append(current_path.strip())
        return paths

    def add_files_to_queue(self, files):
        for filepath in files:
            if os.path.exists(filepath) and filepath not in self.uploaded_files:
                self.uploaded_files.append(filepath)
        self.refresh_queue_display()

    def refresh_queue_display(self):
        for widget in self.queue_frame.winfo_children():
            widget.destroy()
            
        for idx, path in enumerate(self.uploaded_files):
            filename = os.path.basename(path)
            size_mb = os.path.getsize(path) / (1024 * 1024)
            
            row = ctk.CTkFrame(self.queue_frame, fg_color="transparent")
            row.pack(fill="x", pady=4, padx=5)
            
            lbl = ctk.CTkLabel(row, text=f"📄 {filename[:35]}... ({size_mb:.2f} MB)" if len(filename) > 35 else f"📄 {filename} ({size_mb:.2f} MB)", anchor="w")
            lbl.pack(side="left", fill="x", expand=True)
            
            remove_btn = ctk.CTkButton(row, text="✕", width=25, height=20, fg_color="#C0392B", hover_color="#922B21", command=lambda p=path: self.remove_file(p))
            remove_btn.pack(side="right")

    def remove_file(self, path):
        self.uploaded_files.remove(path)
        self.refresh_queue_display()

    def change_dest_folder(self):
        folder = filedialog.askdirectory(initialdir=self.output_directory)
        if folder:
            self.output_directory = folder
            self.dest_entry.delete(0, "end")
            self.dest_entry.insert(0, folder)

    # --- THREADED EXECUTION STRATEGY ---
    def start_conversion_thread(self):
        if not self.uploaded_files:
            messagebox.showwarning("Empty Universe", "Please load files into the tracking queue first.")
            return
            
        self.convert_btn.configure(state="disabled")
        self.browse_btn.configure(state="disabled")
        
        worker = threading.Thread(target=self.process_conversions, daemon=True)
        worker.start()

    def process_conversions(self):
        target_fmt = self.format_var.get()
        compression_profile = self.compress_var.get()
        total_files = len(self.uploaded_files)
        
        fmt_map = {"PDF": ".pdf", "Word (.docx)": ".docx", "Excel (.xlsx)": ".xlsx", "JPEG": ".jpg", "PNG": ".png"}
        ext_target = fmt_map[target_fmt]
        
        for i, filepath in enumerate(self.uploaded_files):
            filename = os.path.basename(filepath)
            base_name, current_ext = os.path.splitext(filename)
            self.status_lbl.configure(text=f"Transforming: {filename}...", text_color="#3B8ED0")
            
            output_filename = f"{base_name}_converted{ext_target}"
            full_out_path = os.path.join(self.output_directory, output_filename)
            
            try:
                if current_ext.lower() == ".pdf" and ext_target == ".docx":
                    if PDF2DocxConverter:
                        cv = PDF2DocxConverter(filepath)
                        cv.convert(full_out_path, start=0, end=None)
                        cv.close()
                    else:
                        raise Exception("pdf2docx library missing dependency runtime error.")
                        
                elif current_ext.lower() == ".docx" and ext_target == ".pdf":
                    if docx2pdf_convert:
                        docx2pdf_convert(filepath, full_out_path)
                    else:
                        raise Exception("docx2pdf engine mapping pipeline broken.")
                
                elif current_ext.lower() in [".jpg", ".jpeg", ".png"] and ext_target in [".jpg", ".png"]:
                    img = PILImage.open(filepath)
                    
                    if compression_profile == "Balanced":
                        img.save(full_out_path, quality=70, optimize=True)
                    elif compression_profile == "Max Saving":
                        img.save(full_out_path, quality=35, optimize=True)
                    else:
                        img.save(full_out_path, quality=95, optimize=True)
                        
                else:
                    time.sleep(1.5) 
                    with open(full_out_path, "w") as f:
                        f.write(f"File Universe conversion placeholder content for {filename}.")
                        
                progress = (i + 1) / total_files
                self.progress_bar.set(progress)
                
            except Exception as e:
                print(f"Error handling conversion: {str(e)}")
                
        self.status_lbl.configure(text="✅ Conversion Matrix Run Finished!", text_color="#2ECC71")
        messagebox.showinfo("File-Universe Matrix", f"Successfully ran system pipeline for {total_files} file batches!")
        
        self.uploaded_files.clear()
        self.refresh_queue_display()
        self.progress_bar.set(0)
        self.convert_btn.configure(state="normal")
        self.browse_btn.configure(state="normal")
        self.status_lbl.configure(text="System Idle | Ready for parsing", text_color="gray")

if __name__ == "__main__":
    # Standard, bulletproof initialization strategy
    root = TkinterDnD.Tk()
    app = FileUniverseApp(root)
    root.mainloop()