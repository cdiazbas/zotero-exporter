try:
    import customtkinter as ctk
except ImportError:
    print("\n" + "!"*60)
    print("CRITICAL: 'customtkinter' library is not installed.")
    print("Please install it by running the following command in your terminal:")
    print("\n    pip install customtkinter\n")
    print("!"*60 + "\n")
    import sys
    sys.exit(1)

import os
import threading
import base64
import datetime
from tkinter import filedialog, messagebox, PhotoImage
from zotero_exporter import run_export, get_collections

# Set appearance and theme
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

# Embedded 64x64 rounded 'Z' icon (High Quality)
ICON_DATA = "iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAYAAACqaXHeAAADNElEQVR4nO2bS08TURiG39ZeMLaYaAW8IUYjLakoiTuDoiRGN2pgoyTGKNHIP9BKJLDRunHT6AovO64bdnSDISHpjqQpqWloAqQRu2iRWzrpbVyQmljOtFM5Zw4znWfZr8x5v6enX9NTxiCKIqoZI+8AvNEF8A7AG1MlT7468F01A2NusMMg53kGOUNQTY0XU05E2beAmpsHyucvKUDtzRco1YekAK00X0CqH6IArTVfgNRX1X8M7hKg1Ve/QHF/+g7gHYA3ugDeAXhT9QIq+jIkl0+9bWhtPEz9un3D8wiurFO9ZtXvAF0A7wC8UY2AyOoWfvzcpH5dJkOwb3i+4r9xnrDj49M2WM27X5ONVAae0RDS2TyNeP+wL3aAw26Ft8dNbD4vihicCGN1TWCyNncBVrMR7x664bBbifXhmSUEFpPM1ucu4PV9J1wn7cTaXCSBb7PLTNfnKuBJRxM63XXEWiyZwtBkGKx/uOIm4EbLMfR2NBFrQiYHz0gIW0KWeQ4uAi4ct6G/ywmDxIG1dyqCaHxbkSyKCzhqs8DbcxE15gPE+nggBn8wrlgeRQVYTDsTv66WPPGDK+vw+aNKRlJWwKt7zWg5VUusJTbT6B9bQDan7JGkYgIeXzuDW631xFo2J6J/bAGJzbRScf6iiIDrLgee3TwrWff5o9S/58uFuYDzDTa86XJJTnx/MI7xQIx1DEmYCjhis+B9jxs1FvLEj8a34Z2KsIxQFmYCzCYj3j5wo/5wDbG+JWThGQlByORYRZAFMwEv7zbDfZo88UURGJoMI5ZMsVpeNkwEPGpvxO1L5IkPAF9nlzEXSbBYumKoC2h3OvC8U3riBxaT+DyzRHvZ/4aqgHP1hzDQ7YJRYuSvrgkYnAgjv4/+N5GqgDuXG3BQYuKns3l4RkPYSGVoLrlnmJwJkrCYjPjy4sqervHrt4DuDwFKiXbgfiLEG10A7wC8qXoBVIegbzoK37SyBxp7pep3gC6AdwDe6AJ4B+CNLqD4Abl3WqiV4v70HUB6UKu7gNSX5A7QmgSpfkq+BbQioVQfZWeA2iWUyy/rtrkCarqZgup9g1pG/xjkHYA3fwA7qezeinze/AAAAABJRU5ErkJggg=="

class ZoteroExporterGUI(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Zotero Exporter")
        self.center_window(400, 460)
        
        # Bring to forefront
        self.lift()
        self.attributes('-topmost', True)
        self.after(500, lambda: self.attributes('-topmost', False))
        self.focus_force()
        
        # Data
        self.collections_map = {} 

        # Set Window Icon from Embedded Base64
        try:
            self.icon_path = os.path.join(os.path.dirname(__file__), "app_icon.png")
            with open(self.icon_path, "wb") as f:
                f.write(base64.b64decode(ICON_DATA))
            
            self.img = PhotoImage(file=self.icon_path)
            self.wm_iconphoto(True, self.img)
        except Exception as e:
            print(f"Icon notice: {e}")

        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(5, weight=1)

        # --- Header ---
        self.header_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.header_frame.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="ew")
        
        self.logo_label = ctk.CTkLabel(self.header_frame, text="Z", font=("Inter", 20, "bold"), 
                                       width=36, height=36, corner_radius=8,
                                       fg_color="#3a7ebf", text_color="white")
        self.logo_label.pack(side="left", padx=(0, 10))

        self.header_label = ctk.CTkLabel(self.header_frame, text="Zotero Exporter", font=("Inter", 18, "bold"))
        self.header_label.pack(side="left")

        # --- Source ---
        self.frame_src = ctk.CTkFrame(self, fg_color="transparent")
        self.frame_src.grid(row=1, column=0, padx=20, pady=(0, 5), sticky="ew")
        
        self.lbl_src = ctk.CTkLabel(self.frame_src, text="SOURCE", font=("Inter", 10, "bold"), text_color="gray60")
        self.lbl_src.pack(anchor="w", pady=(0, 2))
        
        self.entry_zotero = ctk.CTkEntry(self.frame_src, placeholder_text="Zotero Folder", height=32, border_width=0, fg_color=("gray90", "gray20"))
        self.entry_zotero.pack(side="left", fill="x", expand=True, padx=(0, 8))
        
        self.btn_browse_src = ctk.CTkButton(self.frame_src, text="...", width=32, height=32, command=self.browse_zotero, fg_color=("gray80", "gray25"), text_color=("black", "white"), hover_color=("gray70", "gray30"))
        self.btn_browse_src.pack(side="right")
        
        default_zotero = os.path.expanduser("~/Zotero")
        if os.path.exists(default_zotero):
            self.entry_zotero.insert(0, default_zotero)

        # --- Collection ---
        self.frame_col = ctk.CTkFrame(self, fg_color="transparent")
        self.frame_col.grid(row=2, column=0, padx=20, pady=(0, 5), sticky="ew")

        self.lbl_col = ctk.CTkLabel(self.frame_col, text="COLLECTION", font=("Inter", 10, "bold"), text_color="gray60")
        self.lbl_col.pack(anchor="w", pady=(0, 2))
        
        self.combo_col = ctk.CTkComboBox(self.frame_col, values=["All Collections"], command=self.on_collection_change, height=32, border_width=0, fg_color=("gray90", "gray20"), button_color="#3a7ebf")
        self.combo_col.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.combo_col.set("All Collections")
        
        self.btn_refresh = ctk.CTkButton(self.frame_col, text="↺", width=32, height=32, command=self.load_collections, fg_color=("gray80", "gray25"), text_color=("black", "white"), hover_color=("gray70", "gray30"))
        self.btn_refresh.pack(side="right")

        # --- Destination ---
        self.frame_dest = ctk.CTkFrame(self, fg_color="transparent")
        self.frame_dest.grid(row=3, column=0, padx=20, pady=(0, 15), sticky="ew")

        self.lbl_dest = ctk.CTkLabel(self.frame_dest, text="DESTINATION", font=("Inter", 10, "bold"), text_color="gray60")
        self.lbl_dest.pack(anchor="w", pady=(0, 2))

        self.entry_dest = ctk.CTkEntry(self.frame_dest, placeholder_text="Export Folder", height=32, border_width=0, fg_color=("gray90", "gray20"))
        self.entry_dest.pack(side="left", fill="x", expand=True, padx=(0, 8))
        
        self.btn_browse_dest = ctk.CTkButton(self.frame_dest, text="...", width=32, height=32, command=self.browse_dest, fg_color=("gray80", "gray25"), text_color=("black", "white"), hover_color=("gray70", "gray30"))
        self.btn_browse_dest.pack(side="right")

        # --- Action ---
        self.btn_export = ctk.CTkButton(self, text="Start Export", command=self.start_export_thread, 
                                        height=40, font=("Inter", 14, "bold"), fg_color="#3a7ebf", hover_color="#326ca6", corner_radius=8)
        self.btn_export.grid(row=4, column=0, padx=20, pady=(0, 10), sticky="ew")

        # --- Console ---
        self.textbox = ctk.CTkTextbox(self, font=("JetBrains Mono", 10), fg_color=("gray95", "gray10"), corner_radius=8, border_spacing=5)
        self.textbox.grid(row=5, column=0, padx=20, pady=(0, 20), sticky="nsew")

        # Initial Load
        self.load_collections()

    def center_window(self, width, height):
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        x = (screen_width // 2) - (width // 2)
        y = (screen_height // 2) - (height // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def browse_zotero(self):
        path = filedialog.askdirectory(initialdir=self.entry_zotero.get() or "~")
        if path:
            self.entry_zotero.delete(0, "end")
            self.entry_zotero.insert(0, path)
            self.load_collections()

    def browse_dest(self):
        path = filedialog.askdirectory(initialdir=self.entry_dest.get() or "~")
        if path:
            self.entry_dest.delete(0, "end")
            self.entry_dest.insert(0, path)

    def load_collections(self):
        zotero_path = self.entry_zotero.get()
        if not zotero_path or not os.path.exists(os.path.join(zotero_path, "zotero.sqlite")):
            self.log("⚠️ Zotero database not found. Please select a valid path.")
            return

        try:
            collections = get_collections(zotero_path)
            self.collections_map = {name: cid for cid, name in collections}
            options = ["All Collections (Entire Library)"] + list(self.collections_map.keys())
            self.combo_col.configure(values=options)
            self.log(f"✅ Loaded {len(collections)} collections from database.")
        except Exception as e:
            self.log(f"❌ Error loading collections: {e}")

    def on_collection_change(self, choice):
        self.log(f"Selected: {choice}")

    def log(self, message):
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        self.textbox.insert("end", f"[{timestamp}] {message}\n")
        self.textbox.see("end")

    def start_export_thread(self):
        zotero_path = self.entry_zotero.get()
        dest_path = self.entry_dest.get()
        selected_col = self.combo_col.get()

        if not zotero_path or not dest_path:
            messagebox.showwarning("Missing Paths", "Please provide both Zotero and Destination paths.")
            return

        col_id = self.collections_map.get(selected_col)

        self.btn_export.configure(state="disabled", text="⚡ Exporting...")
        self.textbox.delete("0.0", "end")
        self.log(f"Starting export...")
        self.log(f"Source: {zotero_path}")
        self.log(f"Target: {dest_path}")
        self.log(f"Scope: {selected_col}")
        
        thread = threading.Thread(target=self.run_export_task, args=(zotero_path, dest_path, col_id))
        thread.daemon = True
        thread.start()

    def run_export_task(self, zotero_path, dest_path, col_id):
        try:
            total = run_export(zotero_path, dest_path, collection_id=col_id, logger=self.log)
            self.after(0, lambda: messagebox.showinfo("Export Successful", f"Successfully copied {total} PDFs."))
        except Exception as e:
            self.after(0, lambda: messagebox.showerror("Export Failed", f"An error occurred: {e}"))
            self.log(f"❌ ERROR: {e}")
        finally:
            self.after(0, lambda: self.btn_export.configure(state="normal", text="🚀 Start Export"))

if __name__ == "__main__":
    app = ZoteroExporterGUI()
    app.mainloop()
