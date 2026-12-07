#!/bin/bash

# Zotero Exporter macOS App Builder
# This script bundles the Python tool into a standalone .app

echo "🚀 Starting build process..."

# 1. Check/Install dependencies
if ! command -v pyinstaller &> /dev/null; then
    echo "📦 Installing PyInstaller..."
    pip install pyinstaller
fi

if ! pip show customtkinter &> /dev/null; then
    echo "📦 Installing CustomTkinter..."
    pip install customtkinter
fi

# 2. Cleanup old builds
echo "🧹 Cleaning old build files..."
rm -rf build dist

# 3. Handle Icon (Native macOS .icns, every size up to 1024 px, drawn on the fly by icon.py)
echo "🎨 Preparing app icon..."
python3 icon.py app_icon_raw.png 1024 > /dev/null
mkdir -p ZoteroExporter.iconset
for size in 16 32 128 256 512; do
    sips -z $size $size app_icon_raw.png --out ZoteroExporter.iconset/icon_${size}x${size}.png &> /dev/null
    sips -z $((size * 2)) $((size * 2)) app_icon_raw.png --out ZoteroExporter.iconset/icon_${size}x${size}@2x.png &> /dev/null
done
iconutil -c icns ZoteroExporter.iconset
rm -rf ZoteroExporter.iconset app_icon_raw.png

# 4. Create the App
echo "🏗️  Building .app bundle..."
# Note: --onedir is much faster on macOS as it avoids the extraction delay
pyinstaller --noconfirm --onedir --windowed \
    --name "Zotero Exporter" \
    --icon "ZoteroExporter.icns" \
    --collect-all customtkinter \
    --add-data "zotero_exporter.py:." \
    --clean \
    gui.py

# Cleanup icon file
rm ZoteroExporter.icns

echo "--------------------------------------------------"
echo "✅ Build Complete!"
echo "📍 Your app is located in: $(pwd)/dist/Zotero Exporter.app"
echo "💡 You can now drag this to your /Applications folder."
echo "--------------------------------------------------"
