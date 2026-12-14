import tkinter as tk
from ui import FLogAApp

try:
    import pyi_splash
except ImportError:
    pyi_splash = None


def main():
    if pyi_splash:
        pyi_splash.update_text('Abrindo interface...')
    root = tk.Tk()
    _app = FLogAApp(root)
    if pyi_splash:
        root.after(0, lambda: _close_splash(root))
    root.mainloop()


def _close_splash(root):
    pyi_splash.close()
    root.deiconify()
    root.lift()
    root.attributes('-topmost', True)
    root.focus_force()
    root.after(300, lambda: root.attributes('-topmost', False))

if __name__ == '__main__':
    main()
