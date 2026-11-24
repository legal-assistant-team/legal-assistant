import tkinter as tk
from tkinter import scrolledtext

def get_answer():
    question = entry.get()
    # TODO: заменить на ask(question, confirm) из assistant.api
    answer_text = "Согласно ст. 450 ГК РФ, расторжение договора возможно...\n\nИсточник: ГК РФ, ст. 450, ред. от 2026-06-10\nСправочная информация"
    text_area.delete(1.0, tk.END)
    text_area.insert(tk.INSERT, answer_text)

root = tk.Tk()
root.title("Юридический помощник (Макет)")
root.geometry("600x400")

tk.Label(root, text="Введите ваш юридический вопрос:").pack(pady=5)
entry = tk.Entry(root, width=70)
entry.pack(pady=5)

btn = tk.Button(root, text="Спросить", command=get_answer)
btn.pack(pady=10)

text_area = scrolledtext.ScrolledText(root, width=70, height=15)
text_area.pack(pady=10)

root.mainloop()