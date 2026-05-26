import PyInstaller.__main__
import os

# Define project details
script_name = "app.py"
exe_name = "File-Universe"
icon_name = "icon.ico"

# Clean old directories just in case
for folder in ["build", "dist"]:
    if os.path.exists(folder):
        import shutil
        shutil.rmtree(folder, ignore_errors=True)

# Run PyInstaller cleanly from inside Python without the version text file bug
PyInstaller.__main__.run([
    script_name,
    '--noconsole',
    '--onedir',
    f'--name={exe_name}',
    f'--icon={icon_name}',
    '--collect-all=customtkinter',
    '--collect-all=tkinterdnd2',
    '--clean'
])

print("\n--- BUILD SUCCESSFUL! Check the 'dist' folder. ---")