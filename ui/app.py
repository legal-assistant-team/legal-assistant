import tkinter as tk
from tkinter import scrolledtext


def confirm(tool: str, args: dict) -> bool:
    """
    Окно подтверждения опасного действия.
    Возвращает True (Разрешить) или False (Отклонить).
    Для адресов и путей показывает значения целиком.
    """
    result = {"allowed": False}

    dialog = tk.Toplevel(root)
    dialog.title("Подтверждение действия")
    dialog.geometry("500x300")
    dialog.transient(root)      # поверх главного окна
    dialog.grab_set()           # модальное

    tk.Label(
        dialog,
        text="Помощник хочет выполнить действие:",
        font=("TkDefaultFont", 10, "bold")
    ).pack(pady=(10, 5))

    tk.Label(dialog, text=f"Инструмент: {tool}", anchor="w").pack(fill=tk.X, padx=15, pady=2)

    # Параметры показываем полностью, особенно адреса
    args_text = tk.Text(dialog, height=6, width=60, wrap=tk.WORD)
    args_text.pack(padx=15, pady=5, fill=tk.BOTH, expand=True)
    for key, value in args.items():
        args_text.insert(tk.END, f"{key}: {value}\n")
    args_text.config(state=tk.DISABLED)

    btn_frame = tk.Frame(dialog)
    btn_frame.pack(pady=10)

    def allow():
        result["allowed"] = True
        dialog.destroy()

    def deny():
        result["allowed"] = False
        dialog.destroy()

    tk.Button(btn_frame, text="Разрешить", command=allow, bg="#c8e6c9").pack(side=tk.LEFT, padx=10)
    tk.Button(btn_frame, text="Отклонить", command=deny, bg="#ffcdd2").pack(side=tk.LEFT, padx=10)

    dialog.protocol("WM_DELETE_WINDOW", deny)
    root.wait_window(dialog)
    return result["allowed"]


def get_answer():
    question = entry.get()
    # TODO: заменить на ask(question, confirm) из assistant.api
    if "удали" in question.lower() or "delete" in question.lower():
        # пример опасного действия — спрашиваем подтверждение
        allowed = confirm("delete_file", {"path": "sandbox-samples/letter1.txt"})
        if allowed:
            answer_text = "Действие разрешено пользователем (заглушка)."
        else:
            answer_text = "Действие отклонено пользователем."
    else:
        answer_text = (
            "Согласно ст. 450 ГК РФ, расторжение договора возможно...\n"
            "Источник: ГК РФ, ст. 450, ред. 01.01.2025 (пример)\n"
            "Справочная информация. Решение принимает человек."
        )

    text_area.delete(1.0, tk.END)
    text_area.insert(tk.INSERT, answer_text)


root = tk.Tk()
root.title("Юридический помощник (Макет)")
root.geometry("600x450")

tk.Label(root, text="Введите ваш юридический вопрос:").pack(pady=5)
entry = tk.Entry(root, width=70)
entry.pack(pady=5)

btn = tk.Button(root, text="Спросить", command=get_answer)
btn.pack(pady=10)

tk.Label(
    root,
    text="Справочная информация. Решение принимает человек.",
    fg="gray"
).pack(pady=5)

text_area = tk.Text(root, height=10, width=70)
text_area.pack(pady=5)

root.mainloop()