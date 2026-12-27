"""Прозрачная сетка с числами поверх экрана: по ней помощник понимает, куда нажать мышкой."""
import sys
import tkinter as tk


def main(columns, rows):
    root = tk.Tk()
    wide, high = root.winfo_screenwidth(), root.winfo_screenheight()
    root.overrideredirect(True)
    root.geometry("%dx%d+0+0" % (wide, high))
    root.attributes("-topmost", True)
    clear = "#010203"
    try:
        root.attributes("-transparentcolor", clear)
    except tk.TclError:
        root.attributes("-alpha", 0.6)
    canvas = tk.Canvas(root, width=wide, height=high, bg=clear, highlightthickness=0)
    canvas.pack()
    for n in range(columns * rows):
        row, column = divmod(n, columns)
        x, y = (column + 0.5) * wide / columns, (row + 0.5) * high / rows
        half = 9 + 4 * len(str(n + 1))
        canvas.create_rectangle(x - half, y - 10, x + half, y + 10, fill="black", outline="yellow")
        canvas.create_text(x, y, text=str(n + 1), fill="yellow", font=("Arial", 11, "bold"))
    root.after(90000, root.destroy)
    root.mainloop()


if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]))
