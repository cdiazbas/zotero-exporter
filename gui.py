try:
    import customtkinter as ctk
    from PIL import ImageTk
except ImportError:
    print("\n" + "!"*60)
    print("CRITICAL: 'customtkinter' or 'Pillow' is not installed.")
    print("Please install them by running the following command in your terminal:")
    print("\n    pip install customtkinter Pillow\n")
    print("!"*60 + "\n")
    import sys
    sys.exit(1)

import os
import queue
import threading
import datetime
import tkinter as tk
from tkinter import filedialog, messagebox
from zotero_exporter import run_export, get_collections, DEFAULT_ZOTERO_PATH
from icon import make_icon, draw_icon_on_canvas

# Set appearance and theme
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

ALL_COLLECTIONS = "All Collections (Entire Library)"
ACCENT, ACCENT_HOVER = "#2f5fd0", "#284fb0"


class ZoteroExporterGUI(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Zotero Exporter")
        self.center_window(420, 500)

        # Bring to forefront
        self.lift()
        self.attributes('-topmost', True)
        self.after(500, lambda: self.attributes('-topmost', False))
        self.focus_force()

        # Data
        self.collections_map = {}
        self.messages = queue.Queue()  # log lines from the export thread; Tk is only touched from this thread

        # Window icon, drawn on the fly (icon.py)
        try:
            self.window_icon = ImageTk.PhotoImage(make_icon(256))
            self.wm_iconphoto(True, self.window_icon)
        except Exception as e:
            print(f"Icon notice: {e}")

        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(6, weight=1)

        # --- Header ---
        self.header_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.header_frame.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="ew")

        # Drawn with canvas items, not as an image: Tk shows images at one pixel per point, soft on Retina.
        self.logo = tk.Canvas(self.header_frame, width=36, height=36, highlightthickness=0, bd=0,
                              bg=self._apply_appearance_mode(self.cget("fg_color")))
        draw_icon_on_canvas(self.logo, 36)
        self.logo.pack(side="left", padx=(0, 10))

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

        if os.path.exists(DEFAULT_ZOTERO_PATH):
            self.entry_zotero.insert(0, DEFAULT_ZOTERO_PATH)

        # --- Collection ---
        self.frame_col = ctk.CTkFrame(self, fg_color="transparent")
        self.frame_col.grid(row=2, column=0, padx=20, pady=(0, 5), sticky="ew")

        self.lbl_col = ctk.CTkLabel(self.frame_col, text="COLLECTION", font=("Inter", 10, "bold"), text_color="gray60")
        self.lbl_col.pack(anchor="w", pady=(0, 2))

        self.combo_col = ctk.CTkComboBox(self.frame_col, values=[ALL_COLLECTIONS], state="readonly", height=32, border_width=0, fg_color=("gray90", "gray20"), button_color=ACCENT)
        self.combo_col.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.combo_col.set(ALL_COLLECTIONS)

        self.btn_refresh = ctk.CTkButton(self.frame_col, text="↺", width=32, height=32, command=self.load_collections, fg_color=("gray80", "gray25"), text_color=("black", "white"), hover_color=("gray70", "gray30"))
        self.btn_refresh.pack(side="right")

        # --- Destination ---
        self.frame_dest = ctk.CTkFrame(self, fg_color="transparent")
        self.frame_dest.grid(row=3, column=0, padx=20, pady=(0, 10), sticky="ew")

        self.lbl_dest = ctk.CTkLabel(self.frame_dest, text="DESTINATION", font=("Inter", 10, "bold"), text_color="gray60")
        self.lbl_dest.pack(anchor="w", pady=(0, 2))

        self.entry_dest = ctk.CTkEntry(self.frame_dest, placeholder_text="Export Folder", height=32, border_width=0, fg_color=("gray90", "gray20"))
        self.entry_dest.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.btn_browse_dest = ctk.CTkButton(self.frame_dest, text="...", width=32, height=32, command=self.browse_dest, fg_color=("gray80", "gray25"), text_color=("black", "white"), hover_color=("gray70", "gray30"))
        self.btn_browse_dest.pack(side="right")

        # --- Options ---
        self.chk_dry = ctk.CTkCheckBox(self, text="Preview only (copy nothing)", font=("Inter", 12),
                                       checkbox_width=18, checkbox_height=18, fg_color=ACCENT, hover_color=ACCENT_HOVER)
        self.chk_dry.grid(row=4, column=0, padx=20, pady=(0, 12), sticky="w")

        # --- Action ---
        self.btn_export = ctk.CTkButton(self, text="Start Export", command=self.start_export_thread,
                                        height=40, font=("Inter", 14, "bold"), fg_color=ACCENT, hover_color=ACCENT_HOVER, corner_radius=8)
        self.btn_export.grid(row=5, column=0, padx=20, pady=(0, 10), sticky="ew")

        # --- Console ---
        self.textbox = ctk.CTkTextbox(self, font=("JetBrains Mono", 10), fg_color=("gray95", "gray10"), corner_radius=8, border_spacing=5)
        self.textbox.grid(row=6, column=0, padx=20, pady=(0, 20), sticky="nsew")

        # Initial Load
        self.after(100, self.drain_messages)
        self.load_collections()

    def _set_appearance_mode(self, mode_string):
        """Keep the logo's background matched when the system switches light/dark."""
        super()._set_appearance_mode(mode_string)
        if hasattr(self, "logo"):
            self.logo.configure(bg=self._apply_appearance_mode(self.cget("fg_color")))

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
            self.collections_map = {path: cid for cid, path in collections}  # "Parent/Child" paths are unique
            self.combo_col.configure(values=[ALL_COLLECTIONS] + list(self.collections_map))
            self.combo_col.set(ALL_COLLECTIONS)
            self.log(f"✅ Loaded {len(collections)} collections from database.")
        except Exception as e:
            self.log(f"❌ Error loading collections: {e}")

    def log(self, message):
        """Safe from any thread: lines are queued and written by the Tk thread."""
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        self.messages.put(f"[{timestamp}] {message}\n")

    def call_soon(self, fn):
        """Run fn on the Tk thread (safe from any thread)."""
        self.messages.put(fn)

    def drain_messages(self):
        try:
            while True:
                msg = self.messages.get_nowait()
                if callable(msg):
                    msg()
                else:
                    self.textbox.insert("end", msg)
                    self.textbox.see("end")
        except queue.Empty:
            pass
        self.after(100, self.drain_messages)

    def start_export_thread(self):
        zotero_path = self.entry_zotero.get()
        dest_path = self.entry_dest.get()
        selected_col = self.combo_col.get()
        dry_run = bool(self.chk_dry.get())

        if not zotero_path or not dest_path:
            messagebox.showwarning("Missing Paths", "Please provide both Zotero and Destination paths.")
            return

        col_id = self.collections_map.get(selected_col)

        self.btn_export.configure(state="disabled", text="Previewing..." if dry_run else "Exporting...")
        self.textbox.delete("0.0", "end")
        self.log("Starting preview..." if dry_run else "Starting export...")
        self.log(f"Source: {zotero_path}")
        self.log(f"Target: {dest_path}")
        self.log(f"Scope: {selected_col}")

        thread = threading.Thread(target=self.run_export_task, args=(zotero_path, dest_path, col_id, dry_run))
        thread.daemon = True
        thread.start()

    def run_export_task(self, zotero_path, dest_path, col_id, dry_run):
        try:
            s = run_export(zotero_path, dest_path, collection_id=col_id, dry_run=dry_run, logger=self.log)
            verb = "would be copied" if dry_run else "copied"
            text = (f"{s['copied']} PDFs {verb}, {s['unchanged']} already up to date.")
            if s["missing"] or s["skipped"]:
                text += f"\n{s['missing']} missing on disk, {s['skipped']} skipped (see the log)."
            self.call_soon(lambda: messagebox.showinfo("Preview" if dry_run else "Export Successful", text))
        except Exception as e:
            self.log(f"❌ ERROR: {e}")
            self.call_soon(lambda e=e: messagebox.showerror("Export Failed", f"An error occurred: {e}"))
        finally:
            self.call_soon(lambda: self.btn_export.configure(state="normal", text="Start Export"))


if __name__ == "__main__":
    app = ZoteroExporterGUI()
    app.mainloop()
