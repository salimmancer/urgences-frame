"""
main.py
Lance l'application du service des urgences.
"""

import tkinter as tk
from accueil import Accueil
import theme


def main():
    root = tk.Tk()
    root.title("Service des Urgences — Frames, Scripts et Réseaux sémantiques")
    root.configure(bg=theme.BG)
    root.minsize(900, 620)
    theme.appliquer_styles(root)
    theme.centrer(root, 1000, 680)
    Accueil(root).pack(fill="both", expand=True)
    root.mainloop()


if __name__ == "__main__":
    main()