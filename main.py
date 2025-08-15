import sys
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

try:
    import mpmath as mp
except ImportError:
    raise SystemExit("mpmath is required. Install with: pip install mpmath")

try:
    import matplotlib
    matplotlib.use("TkAgg")
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
except ImportError:
    raise SystemExit("matplotlib is required. Install with: pip install matplotlib")


class ZetaExplorer(ttk.Frame):
    def __init__(self, master):
        super().__init__(master)
        self.pack(fill=tk.BOTH, expand=True)
        self._setup_theme()
        self._build_ui()
        self._bind_events()

    def _setup_theme(self):
        try:
            ttk.Style().theme_use("clam")
        except:
            pass

        self.colors = {
            "base_fg": "#e6e6e6",
            "base_bg": "#0f1115",
            "card_bg": "#161a22",
            "accent": "#7aa2f7",
            "danger": "#f7768e",
            "ok": "#9ece6a",
            "warn": "#e0af68",
        }

        style = ttk.Style()
        self.master.configure(bg=self.colors["base_bg"])
        style.configure("TFrame", background=self.colors["base_bg"])
        style.configure("Card.TFrame", background=self.colors["card_bg"])
        style.configure("TNotebook", background=self.colors["base_bg"], borderwidth=0)
        style.configure("TNotebook.Tab", padding=(14, 8), background=self.colors["card_bg"], foreground=self.colors["base_fg"])
        style.map("TNotebook.Tab", background=[("selected", self.colors["accent"])], foreground=[("selected", "#0b1020")])
        style.configure("TLabel", background=self.colors["card_bg"], foreground=self.colors["base_fg"])
        style.configure("TLabelframe", background=self.colors["card_bg"], foreground=self.colors["base_fg"])
        style.configure("TLabelframe.Label", background=self.colors["card_bg"], foreground=self.colors["base_fg"])
        style.configure("TEntry", fieldbackground="#0b0e14", background="#0b0e14", foreground=self.colors["base_fg"])
        style.configure("TButton", padding=(12, 8), background=self.colors["accent"], foreground="#0b1020")
        style.map("TButton", background=[("active", self.colors["ok"])])

    def _build_ui(self):
        self._build_header()
        self._build_config_panel()
        self._build_result_panel()
        self._build_tabs()

    def _bind_events(self):
        self.sigma_entry.bind("<Return>", lambda e: self.evaluate_zeta())
        self.t_entry.bind("<Return>", lambda e: self.evaluate_zeta())

    # ----------------------- Header -----------------------
    def _build_header(self):
        top = ttk.Frame(self, style="TFrame")
        top.pack(side=tk.TOP, fill=tk.X)

        title = tk.Label(top, text="Riemann Zeta Explorer", fg=self.colors["base_fg"], bg=self.colors["base_bg"], font=("Segoe UI", 20, "bold"))
        title.pack(side=tk.LEFT, padx=12, pady=10)

        self.status = tk.Label(top, text="ready", fg=self.colors["warn"], bg=self.colors["base_bg"], font=("Consolas", 11))
        self.status.pack(side=tk.RIGHT, padx=12)

    # ----------------------- Config Panel -----------------------
    def _build_config_panel(self):
        cfg = ttk.Frame(self, style="Card.TFrame")
        cfg.pack(side=tk.TOP, fill=tk.X, padx=12, pady=8)

        # Zeta inputs
        zeta_frame = ttk.Frame(cfg, style="Card.TFrame")
        zeta_frame.pack(side=tk.LEFT, padx=10, pady=10)
        ttk.Label(zeta_frame, text="σ (Re)").grid(row=0, column=0, sticky="w")
        self.sigma_entry = ttk.Entry(zeta_frame, width=10)
        self.sigma_entry.insert(0, "0.5")
        self.sigma_entry.grid(row=1, column=0, padx=(0, 8))
        ttk.Label(zeta_frame, text="t (Im)").grid(row=0, column=1, sticky="w")
        self.t_entry = ttk.Entry(zeta_frame, width=12)
        self.t_entry.insert(0, "14.134725")
        self.t_entry.grid(row=1, column=1, padx=(0, 8))
        self.eval_btn = ttk.Button(zeta_frame, text="Evaluate ζ(s)", command=self.evaluate_zeta)
        self.eval_btn.grid(row=1, column=2, padx=6)

        # Precision
        prec_frame = ttk.Frame(cfg, style="Card.TFrame")
        prec_frame.pack(side=tk.LEFT, padx=10, pady=10)
        ttk.Label(prec_frame, text="Precision (dps)").grid(row=0, column=0, sticky="w")
        self.prec_var = tk.IntVar(value=50)
        self.prec_scale = ttk.Scale(prec_frame, from_=20, to=200, orient=tk.HORIZONTAL, command=self._on_prec_move)
        self.prec_scale.set(self.prec_var.get())
        self.prec_scale.grid(row=1, column=0, sticky="ew", padx=(0, 8))
        prec_frame.columnconfigure(0, weight=1)

        # Actions
        action_frame = ttk.Frame(cfg, style="Card.TFrame")
        action_frame.pack(side=tk.LEFT, padx=10, pady=10)
        self.copy_btn = ttk.Button(action_frame, text="Copy Result", command=self.copy_result)
        self.copy_btn.pack(side=tk.LEFT, padx=6)
        self.save_plot_btn = ttk.Button(action_frame, text="Save Plot", command=self.save_plot)
        self.save_plot_btn.pack(side=tk.LEFT, padx=6)

    # ----------------------- Result Panel -----------------------
    def _build_result_panel(self):
        res_card = ttk.Labelframe(self, text="ζ(s) Result", style="TLabelframe")
        res_card.pack(side=tk.TOP, fill=tk.X, padx=12, pady=8)
        self.result_text = tk.Text(res_card, height=3, bg="#0b0e14", fg=self.colors["ok"], insertbackground=self.colors["base_fg"], relief=tk.FLAT)
        self.result_text.pack(fill=tk.X, padx=8, pady=8)

    # ----------------------- Tabs -----------------------
    def _build_tabs(self):
        self.nb = ttk.Notebook(self)
        self.nb.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 12))

        self.tab_plot = ttk.Frame(self.nb, style="Card.TFrame")
        self.tab_zero = ttk.Frame(self.nb, style="Card.TFrame")
        self.tab_euler = ttk.Frame(self.nb, style="Card.TFrame")
        self.nb.add(self.tab_plot, text="Plotter")
        self.nb.add(self.tab_zero, text="Zeros")
        self.nb.add(self.tab_euler, text="Euler Product")

        self._build_plot_tab()
        self._build_zeros_tab()
        self._build_euler_tab()

    # ----------------------- Tab Builders -----------------------
    def _build_plot_tab(self):
        top = ttk.Frame(self.tab_plot, style="Card.TFrame")
        top.pack(side=tk.TOP, fill=tk.X, padx=10, pady=10)

        self.plot_sigma = tk.DoubleVar(value=0.5)
        self.plot_tmin = tk.DoubleVar(value=0.0)
        self.plot_tmax = tk.DoubleVar(value=50.0)
        self.plot_pts = tk.IntVar(value=800)
        self.plot_mode = tk.StringVar(value="abs")

        self._plot_sigma_entry = self._create_labeled_entry(top, "σ", "0.5", 0, 0)
        self._plot_tmin_entry = self._create_labeled_entry(top, "t min", "0.0", 0, 1)
        self._plot_tmax_entry = self._create_labeled_entry(top, "t max", "50.0", 0, 2)
        self._plot_pts_entry = self._create_labeled_entry(top, "points", "800", 0, 3)

        ttk.Radiobutton(top, text="|ζ|", value="abs", variable=self.plot_mode).grid(row=1, column=4, padx=4)
        ttk.Radiobutton(top, text="Re", value="real", variable=self.plot_mode).grid(row=1, column=5, padx=4)
        ttk.Radiobutton(top, text="Im", value="imag", variable=self.plot_mode).grid(row=1, column=6, padx=4)

        self.btn_plot = ttk.Button(top, text="Plot", command=self.plot_curve)
        self.btn_plot.grid(row=1, column=7, padx=8)

        fig = Figure(figsize=(8, 4.6), dpi=100)
        self.ax = fig.add_subplot(111)
        self.ax.set_facecolor("#0b0e14")
        self.ax.tick_params(colors=self.colors["base_fg"])
        self.ax.set_title("ζ(σ+it) along t", color=self.colors["base_fg"])
        self.ax.grid(True, alpha=0.2)
        self.canvas = FigureCanvasTkAgg(fig, master=self.tab_plot)
        self.canvas_widget = self.canvas.get_tk_widget()
        self.canvas_widget.configure(bg=self.colors["card_bg"], highlightthickness=0)
        self.canvas_widget.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    def _build_zeros_tab(self):
        top = ttk.Frame(self.tab_zero, style="Card.TFrame")
        top.pack(side=tk.TOP, fill=tk.X, padx=10, pady=10)

        self.zero_count = tk.IntVar(value=10)
        self.btn_list_zeros = ttk.Button(top, text="List First N Zeros", command=self.list_zeros)
        self.btn_list_zeros.pack(side=tk.LEFT)
        sp = ttk.Spinbox(top, from_=1, to=1000, width=6, textvariable=self.zero_count)
        sp.pack(side=tk.LEFT, padx=8)

        self.zero_text = tk.Text(self.tab_zero, height=18, bg="#0b0e14", fg=self.colors["base_fg"], insertbackground=self.colors["base_fg"], relief=tk.FLAT)
        self.zero_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    def _build_euler_tab(self):
        top = ttk.Frame(self.tab_euler, style="Card.TFrame")
        top.pack(side=tk.TOP, fill=tk.X, padx=10, pady=10)

        self.euler_sigma_entry = self._create_labeled_entry(top, "σ (>1)", "2.0", 0, 0)
        self.euler_terms_entry = self._create_labeled_entry(top, "terms", "200", 0, 1)

        self.btn_euler = ttk.Button(top, text="Compute Partial Euler Product", command=self.euler_product)
        self.btn_euler.pack(side=tk.LEFT, padx=10)

        self.euler_text = tk.Text(self.tab_euler, height=18, bg="#0b0e14", fg=self.colors["base_fg"], insertbackground=self.colors["base_fg"], relief=tk.FLAT)
        self.euler_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    # ----------------------- Helpers -----------------------
    def _create_labeled_entry(self, parent, label, default, row, column):
        ttk.Label(parent, text=label).grid(row=0, column=column)
        entry = ttk.Entry(parent, width=8)
        entry.insert(0, default)
        entry.grid(row=1, column=column, padx=4)
        return entry

    def _set_status(self, text, color=None):
        self.status.configure(text=text, fg=color or self.colors["warn"])
        self.status.update_idletasks()

    def _run_thread(self, target):
        threading.Thread(target=target, daemon=True).start()

    def _on_prec_move(self, v):
        try:
            self.prec_var.set(int(float(v)))
        except:
            pass

    def _parse_inputs(self):
        try:
            sigma = float(self.sigma_entry.get())
            t = float(self.t_entry.get())
            p = int(self.prec_var.get())
            return sigma, t, p
        except Exception as e:
            messagebox.showerror("Input error", str(e))
            raise

    # ----------------------- Computations -----------------------
    def evaluate_zeta(self):
        def work():
            self._set_status("computing…")
            try:
                sigma, t, p = self._parse_inputs()
                mp.mp.dps = p
                s = mp.mpc(sigma, t)
                val = mp.zeta(s)
                txt = f"s = {sigma} + {t}i\nζ(s) = {val}\n|ζ(s)| = {abs(val)}"
                self.result_text.delete("1.0", tk.END)
                self.result_text.insert(tk.END, txt)
                self._set_status("done", self.colors["ok"])
            except:
                self._set_status("error", self.colors["danger"])
        self._run_thread(work)

    def plot_curve(self):
        def work():
            self._set_status("plotting…")
            try:
                sigma = float(self._plot_sigma_entry.get())
                tmin = float(self._plot_tmin_entry.get())
                tmax = float(self._plot_tmax_entry.get())
                pts = int(self._plot_pts_entry.get())
                mp.mp.dps = int(self.prec_var.get())
                ts = [tmin + (tmax - tmin) * i / (pts - 1) for i in range(pts)]
                ys = [abs(mp.zeta(mp.mpc(sigma, t))) if self.plot_mode.get() == "abs"
                      else mp.re(mp.zeta(mp.mpc(sigma, t))) if self.plot_mode.get() == "real"
                      else mp.im(mp.zeta(mp.mpc(sigma, t))) for t in ts]
                self.ax.clear()
                self.ax.set_facecolor("#0b0e14")
                self.ax.tick_params(colors=self.colors["base_fg"])
                self.ax.grid(True, alpha=0.2)
                self.ax.plot(ts, [float(v) for v in ys])
                self.ax.set_title(f"ζ({sigma}+it), mode={self.plot_mode.get()}", color=self.colors["base_fg"])
                self.ax.set_xlabel("t", color=self.colors["base_fg"])
                self.ax.set_ylabel("value", color=self.colors["base_fg"])
                self.canvas.draw_idle()
                self._set_status("done", self.colors["ok"])
            except:
                self._set_status("error", self.colors["danger"])
        self._run_thread(work)

    def list_zeros(self):
        def work():
            self._set_status("finding zeros…")
            try:
                n = int(self.zero_count.get())
                mp.mp.dps = int(self.prec_var.get())
                self.zero_text.delete("1.0", tk.END)
                for k in range(1, n + 1):
                    t = mp.zetazero(k)
                    self.zero_text.insert(tk.END, f"{k}: 1/2 + {t} i\n")
                self._set_status("done", self.colors["ok"])
            except:
                self._set_status("error", self.colors["danger"])
        self._run_thread(work)

    def euler_product(self):
        def work():
            self._set_status("computing product…")
            try:
                sigma = float(self.euler_sigma_entry.get())
                terms = int(self.euler_terms_entry.get())
                mp.mp.dps = int(self.prec_var.get())
                if sigma <= 1.0:
                    self._set_status(">1 required", self.colors["danger"])
                    return
                s = mp.mpc(sigma, 0.0)
                primes = [p for p in range(2, 10000) if mp.isprime(p)][:terms]
                prod = mp.mpf(1)
                for p in primes:
                    prod *= 1 / (1 - p ** (-s))
                series = mp.nsum(lambda n: 1 / (n ** s), [1, mp.inf])
                self.euler_text.delete("1.0", tk.END)
                self.euler_text.insert(tk.END, f"σ = {sigma}\nEuler product ({terms} primes) ≈ {prod}\nDirichlet series (∞) ≈ {series}\nabs diff ≈ {abs(prod - series)}\n")
                self._set_status("done", self.colors["ok"])
            except:
                self._set_status("error", self.colors["danger"])
        self._run_thread(work)

    # ----------------------- Clipboard & Saving -----------------------
    def copy_result(self):
        try:
            txt = self.result_text.get("1.0", tk.END)
            self.clipboard_clear()
            self.clipboard_append(txt)
            self._set_status("copied", self.colors["ok"])
        except:
            self._set_status("copy error", self.colors["danger"])

    def save_plot(self):
        try:
            f = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG","*.png"), ("SVG","*.svg"), ("PDF","*.pdf")])
            if f:
                self.canvas.figure.savefig(f, bbox_inches="tight")
                self._set_status("saved", self.colors["ok"])
        except:
            self._set_status("save error", self.colors["danger"])


def main():
    root = tk.Tk()
    root.title("Riemann Zeta Explorer")
    root.geometry("1040x720")
    try:
        root.iconbitmap("")
    except:
        pass
    app = ZetaExplorer(root)
    root.mainloop()


if __name__ == "__main__":
    main()
