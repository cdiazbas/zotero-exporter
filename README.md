# Zotero Exporter

**Minimalist PDF exporter for Zotero.**

Exports your library or specific collections to a local folder, preserving the hierarchy.

### Features
- **Clean Interface**: Ultra-compact, modern GUI (no installation required).
- **Smart Filtering**: Select specific collections; empty ones are hidden.
- **Hierarchy**: Recreates your Zotero folder structure on disk.

### Usage

1. **Install Dependency**:
   ```bash
   pip install customtkinter
   ```

2. **Run App**:
   ```bash
   python3 gui.py
   ```
   *Make sure Zotero is closed.*

### CLI
```bash
python3 zotero_exporter.py --zotero-base-path "~/Zotero" --destination-dir "output"
```

---
*Based on the original work by **Jaime Ruiz Serra** and **@bacille** (BacilleX):*
- [Jaime's Zotero Forum Discussion](https://forums.zotero.org/discussion/118230/wild-idea-notebooklm-like-search-in-zotero)
- [Jaime's Original Gist](https://gist.github.com/RuizSerra/6a657f6f0b2ce1e5d14a74a29fa68b8d)
- [BacilleX's GitHub Repository](https://github.com/BacilleX/Zotero-Library-PDF-exporter)
