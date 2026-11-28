import customtkinter as ctk
from modulos.Interfaz import InterfazQuiz

def main() -> None:
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
    InterfazQuiz().mainloop()

if __name__ == "__main__":
    main()