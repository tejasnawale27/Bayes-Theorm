#!/usr/bin/env python3
# bayes_app_full.py
# A full Tkinter app demonstrating Bayes' theorem with a decorated top navbar,
# background image, theory page with formula image, calculators, multi-hypothesis
# tools, CSV import/export, and plotting. Written to be clear and extendable.

import os
import csv
import math
import random
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from PIL import Image, ImageTk
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# ----------------------------
# Helper / Utility functions
# ----------------------------

def resource_path(rel_path: str) -> str:
    """
    Return an absolute path for a resource bundled with the project.
    Useful when running from different working directories.
    """
    base = os.path.abspath(".")
    return os.path.join(base, rel_path)

def set_background(frame: tk.Frame, image_path: str = "images/bg.jpg"):
    """
    Set a background image on a frame. Resizes to the current window size if possible.
    Returns the label widget used for the background (so it doesn't get garbage-collected).
    If image not found or opening fails, does nothing.
    """
    path = resource_path(image_path)
    if not os.path.exists(path):
        return None
    try:
        img = Image.open(path)
        # We will attempt to resize to a large default; Tk will clip as needed.
        img = img.resize((1600, 900), Image.LANCZOS)
        tk_img = ImageTk.PhotoImage(img)
        label = tk.Label(frame, image=tk_img)
        label.image = tk_img
        label.place(x=0, y=0, relwidth=1, relheight=1)
        return label
    except Exception:
        return None

def parse_prob_value(s: str):
    """
    Parse a string that may be a decimal (0.05), a percent (5 or 5%) into a float (0..1).
    Returns None for invalid input.
    - If value > 1 and <=100 we interpret as percent -> divide by 100.
    - Strings with trailing '%' are parsed as percent.
    """
    if s is None:
        return None
    s = str(s).strip()
    if s == "":
        return None
    # handle trailing percent
    try:
        if s.endswith('%'):
            v = float(s[:-1].strip())
            return v / 100.0
        v = float(s)
        if v > 1 and v <= 100:  # likely a percentage (like 5 meaning 5%)
            return v / 100.0
        return v
    except Exception:
        return None

def safe_float(s, default=None):
    try:
        return float(s)
    except Exception:
        return default

def bayes_single(pA, pBgivenA, pBgivenNotA):
    """
    Two hypothesis Bayes formula: P(A|B)
    """
    if pA is None or pBgivenA is None or pBgivenNotA is None:
        return None
    pNotA = 1.0 - pA
    numerator = pBgivenA * pA
    denominator = numerator + pBgivenNotA * pNotA
    if denominator == 0:
        return None
    return numerator / denominator

def bayes_multiple(priors, likelihoods):
    """
    Compute Bayes posterior for multiple hypotheses.
    priors and likelihoods must be same length.
    Returns: (posteriors, numerators, evidence)
    """
    if len(priors) != len(likelihoods):
        raise ValueError("priors and likelihoods must be same length")
    numerators = [p * l for p,l in zip(priors, likelihoods)]
    evidence = sum(numerators)
    if evidence == 0:
        posteriors = [0.0 for _ in numerators]
    else:
        posteriors = [n / evidence for n in numerators]
    return posteriors, numerators, evidence

# ----------------------------
# Main Application
# ----------------------------

class BayesApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Bayes’ Theorem Learning Studio")
        # Preferred starting size
        self.geometry("1100x720")
        # allow resizing so background and layout adapt
        self.minsize(900, 600)

        # Top navigation bar frame (decorated)
        self.top_nav = tk.Frame(self, bg="#0b3d91", height=56)
        self.top_nav.pack(side="top", fill="x")

        # Title on the left side of nav
        self._create_nav_branding(self.top_nav)

        # Container for pages
        self.container = tk.Frame(self, bg="#f0f4f8")
        self.container.pack(side="top", fill="both", expand=True)

        # Create pages dictionary and instantiate pages
        self.frames = {}
        for F in (HomePage, TheoryPage, CalculatorPage, MultiHypothesisPage, ExamplesPage, TablePage, VisualizationPage):
            page_name = F.__name__
            frame = F(parent=self.container, controller=self)
            self.frames[page_name] = frame
            # Place frames on top of each other; raise when needed
            frame.place(relx=0, rely=0, relwidth=1, relheight=1)

        # Navigation buttons (centered)
        self._create_nav_buttons(self.top_nav)

        # Show home page
        self.show_frame("HomePage")

    def _create_nav_branding(self, parent):
        """
        Left side branding — app icon and title
        """
        left = tk.Frame(parent, bg="#0b3d91")
        left.pack(side="left", padx=12)
        # small decorative icon (circle)
        canvas = tk.Canvas(left, width=42, height=42, bg="#0b3d91", highlightthickness=0)
        canvas.create_oval(4,4,38,38, fill="#ffcc00", outline="#ffd966")
        canvas.pack(side="left")
        lbl = tk.Label(left, text="Bayes Studio", bg="#0b3d91", fg="white", font=("Segoe UI", 14, "bold"))
        lbl.pack(side="left", padx=8)

    def _create_nav_buttons(self, parent):
        """
        Create nicely-spaced navigation buttons across the top bar.
        """
        # central frame inside nav to hold buttons
        center = tk.Frame(parent, bg="#0b3d91")
        center.pack(side="left", padx=60)

        # mapping label -> page_name
        nav_items = [
            ("Home", "HomePage"),
            ("Theory", "TheoryPage"),
            ("Calculator", "CalculatorPage"),
            ("Multiple Hypotheses", "MultiHypothesisPage"),
            ("Examples", "ExamplesPage"),
            ("Table & Graphs", "TablePage"),
            ("Visualization", "VisualizationPage"),
        ]

        # style for ttk buttons
        style = ttk.Style()
        style.theme_use('default')
        style.configure("Nav.TButton", font=("Segoe UI", 10, "bold"), foreground="#062a56", padding=6)

        # create buttons
        for i, (text, page) in enumerate(nav_items):
            b = ttk.Button(center, text=text, style="Nav.TButton", command=lambda p=page: self.show_frame(p))
            b.grid(row=0, column=i, padx=8, pady=6)

        # right-aligned utility buttons
        right = tk.Frame(parent, bg="#0b3d91")
        right.pack(side="right", padx=12)
        qbt = ttk.Button(right, text="Quit", command=self._on_quit)
        qbt.pack(side="right")

    def show_frame(self, page_name):
        """
        Raise the requested page.
        """
        frame = self.frames.get(page_name)
        if frame:
            frame.tkraise()

    def _on_quit(self):
        if messagebox.askokcancel("Quit", "Do you really want to quit?"):
            self.destroy()

# ----------------------------
# Home Page
# ----------------------------

class HomePage(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        # background
        set_background(self, "images/bg.jpg")

        # content container (semi-opaque)
        panel = tk.Frame(self, bg="#f7fbff", bd=0)
        panel.place(relx=0.06, rely=0.06, relwidth=0.88, relheight=0.88)

        title = tk.Label(panel, text="Bayes’ Theorem Learning Studio",
                         font=("Segoe UI", 24, "bold"), bg="#f7fbff", fg="#0b3d91")
        title.pack(pady=(26, 6))

        subtitle = tk.Label(panel, text="Interactive playground to learn Bayesian reasoning",
                            font=("Segoe UI", 12), bg="#f7fbff", fg="#214a74")
        subtitle.pack()

        # Formula image (if available)
        formula_path = resource_path("images/formula.png")
        if os.path.exists(formula_path):
            try:
                img = Image.open(formula_path)
                img = img.resize((540, 160), Image.LANCZOS)
                self._formula_img = ImageTk.PhotoImage(img)
                tk.Label(panel, image=self._formula_img, bg="#f7fbff").pack(pady=18)
            except Exception:
                # ignore image errors
                pass
        else:
            # fallback textual formula
            tk.Label(panel, text="P(A|B) = P(B|A) × P(A) / P(B)",
                     font=("Segoe UI", 18, "bold"), bg="#f7fbff", fg="#0b3d91").pack(pady=18)

        intro = (
            "Welcome! Use the top navigation to explore the theory, run calculations, "
            "create multi-hypothesis examples, import CSV tables and visualize priors vs posteriors."
        )
        tk.Label(panel, text=intro, wraplength=820, justify="center",
                 font=("Segoe UI", 11), bg="#f7fbff", fg="#17324d").pack(padx=24, pady=10)

        # quick action buttons
        actions = tk.Frame(panel, bg="#f7fbff")
        actions.pack(pady=12)
        ttk.Button(actions, text="Open Calculator", command=lambda: controller.show_frame("CalculatorPage")).pack(side="left", padx=8)
        ttk.Button(actions, text="Load Sample CSV", command=self._save_and_load_sample).pack(side="left", padx=8)
        ttk.Button(actions, text="Show Example Visualization", command=lambda: controller.show_frame("VisualizationPage")).pack(side="left", padx=8)

    def _save_and_load_sample(self):
        # create a small sample Bayes CSV and open the Table page with it
        sample = [
            ["Hypothesis", "Prior", "Likelihood", "Numerator", "Posterior"],
            ["Disease", "0.01", "0.99", "0.0099", "0.16666667"],
            ["NoDisease", "0.99", "0.05", "0.0495", "0.83333333"],
        ]
        path = os.path.join(os.getcwd(), "sample_bayes.csv")
        try:
            with open(path, "w", newline='') as f:
                writer = csv.writer(f)
                writer.writerows(sample)
            messagebox.showinfo("Sample Saved", f"Sample CSV saved to: {path}\nYou can load it from Table & Graphs page.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save sample CSV: {e}")

# ----------------------------
# Theory Page
# ----------------------------

class TheoryPage(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        set_background(self, "images/bg.jpg")

        panel = tk.Frame(self, bg="#f7fbff")
        panel.place(relx=0.06, rely=0.06, relwidth=0.88, relheight=0.88)

        title = tk.Label(panel, text="Understanding Bayes’ Theorem",
                         font=("Segoe UI", 22, "bold"), bg="#f7fbff", fg="#0b3d91")
        title.pack(pady=(18, 8))

        # formula image under heading
        formula_path = resource_path("images/formula.png")
        if os.path.exists(formula_path):
            try:
                img = Image.open(formula_path)
                img = img.resize((720, 200), Image.LANCZOS)
                self._theory_formula_img = ImageTk.PhotoImage(img)
                tk.Label(panel, image=self._theory_formula_img, bg="#f7fbff").pack(pady=8)
            except Exception:
                tk.Label(panel, text="P(A|B) = P(B|A) × P(A) / P(B)",
                         font=("Segoe UI", 18, "bold"), bg="#f7fbff", fg="#0b3d91").pack(pady=8)
        else:
            tk.Label(panel, text="P(A|B) = P(B|A) × P(A) / P(B)",
                     font=("Segoe UI", 18, "bold"), bg="#f7fbff", fg="#0b3d91").pack(pady=8)

        # long explanatory text (helpful for teaching) - kept reasonably sized
        text = (
            "Intuition:\n"
            "- Bayes' theorem lets us update our beliefs about hypothesis A after seeing evidence B.\n\n"
            "Two-hypothesis form:\n"
            "P(A|B) = P(B|A) P(A) / [ P(B|A)P(A) + P(B|not A)P(not A) ]\n\n"
            "Multiple hypotheses form:\n"
            "P(Hi|E) = P(E|Hi) P(Hi) / ( Σ_j P(E|Hj) P(Hj) )\n\n"
            "Examples and applications: medical testing, spam detection, fault diagnosis, and machine learning.\n"
            "Always pay attention to base-rates (priors) — small priors can keep posteriors small even when tests have high sensitivity.\n"
        )
        lbl = tk.Label(panel, text=text, font=("Segoe UI", 11), bg="#f7fbff", fg="#17324d", justify="left", wraplength=820)
        lbl.pack(padx=20, pady=12)

# ----------------------------
# Calculator Page
# ----------------------------

class CalculatorPage(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        set_background(self, "images/bg.jpg")

        panel = tk.Frame(self, bg="#f7fbff")
        panel.place(relx=0.06, rely=0.06, relwidth=0.88, relheight=0.88)

        tk.Label(panel, text="Bayes Calculator (Simple Two Outcome)",
                 font=("Segoe UI", 20, "bold"), bg="#f7fbff", fg="#0b3d91").pack(pady=(14,8))

        form = tk.Frame(panel, bg="#f7fbff")
        form.pack(pady=6)

        # Input fields and labels
        ttk.Label(form, text="Prior P(A) (e.g., 0.01 or 1 or 1%):").grid(row=0, column=0, sticky="w", padx=6, pady=6)
        self.entry_prior = ttk.Entry(form, width=12); self.entry_prior.grid(row=0, column=1, padx=6, pady=6)

        ttk.Label(form, text="P(B|A) (likelihood) :").grid(row=1, column=0, sticky="w", padx=6, pady=6)
        self.entry_lik_a = ttk.Entry(form, width=12); self.entry_lik_a.grid(row=1, column=1, padx=6, pady=6)

        ttk.Label(form, text="P(B|not A) (false positive):").grid(row=2, column=0, sticky="w", padx=6, pady=6)
        self.entry_lik_not_a = ttk.Entry(form, width=12); self.entry_lik_not_a.grid(row=2, column=1, padx=6, pady=6)

        ttk.Button(form, text="Compute P(A|B)", command=self._compute).grid(row=3, column=0, columnspan=2, pady=12)

        self.result_var = tk.StringVar()
        ttk.Label(panel, textvariable=self.result_var, font=("Segoe UI", 14, "bold"), background="#f7fbff").pack(pady=10)

        # Tip text
        tip = ("Tip: You can enter probabilities as decimals (0.01) or percentages (1 or 1%). "
               "Values >1 and <=100 are interpreted as percentages.")
        tk.Label(panel, text=tip, bg="#f7fbff", fg="#17324d").pack(pady=(8,18), padx=20)

    def _compute(self):
        pA = parse_prob_value(self.entry_prior.get())
        pB_given_A = parse_prob_value(self.entry_lik_a.get())
        pB_given_notA = parse_prob_value(self.entry_lik_not_a.get())

        if pA is None or pB_given_A is None or pB_given_notA is None:
            messagebox.showerror("Input error", "Please enter valid probabilities (e.g., 0.01, 1, or 1%).")
            return

        posterior = bayes_single(pA, pB_given_A, pB_given_notA)
        if posterior is None:
            self.result_var.set("Calculation failed (check inputs).")
        else:
            self.result_var.set(f"P(A|B) = {posterior:.6f}  ({posterior*100:.3f}%)")

# ----------------------------
# Multi-hypothesis Page
# ----------------------------

class MultiHypothesisPage(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        set_background(self, "images/bg.jpg")

        panel = tk.Frame(self, bg="#f7fbff")
        panel.place(relx=0.02, rely=0.04, relwidth=0.96, relheight=0.92)

        tk.Label(panel, text="Multiple Hypotheses Bayes",
                 font=("Segoe UI", 20, "bold"), bg="#f7fbff", fg="#0b3d91").pack(pady=10)

        control = tk.Frame(panel, bg="#f7fbff")
        control.pack(fill="x", pady=8)

        tk.Label(control, text="Number of hypotheses:", bg="#f7fbff").pack(side="left", padx=6)
        self.spin = tk.Spinbox(control, from_=2, to=12, width=3, command=self._build_inputs)
        self.spin.pack(side="left", padx=6)
        ttk.Button(control, text="Build", command=self._build_inputs).pack(side="left", padx=6)

        # dynamic inputs area
        self.inputs_frame = tk.Frame(panel, bg="#f7fbff")
        self.inputs_frame.pack(fill="both", expand=False, padx=12, pady=8)

        # results treeview
        result_frame = tk.Frame(panel, bg="#f7fbff")
        result_frame.pack(fill="both", expand=True, padx=12, pady=8)

        columns = ("Hypothesis", "Prior", "Likelihood", "Numerator", "Posterior")
        self.tree = ttk.Treeview(result_frame, columns=columns, show="headings", height=8)
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=140, anchor="center")
        self.tree.pack(side="left", fill="both", expand=True)

        scrollbar = ttk.Scrollbar(result_frame, orient="vertical", command=self.tree.yview)
        scrollbar.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=scrollbar.set)

        # bottom buttons
        bottom = tk.Frame(panel, bg="#f7fbff")
        bottom.pack(fill="x", padx=12, pady=6)
        ttk.Button(bottom, text="Compute Posteriors", command=self._compute).pack(side="left", padx=6)
        ttk.Button(bottom, text="Show Graph", command=self._show_graph).pack(side="left", padx=6)
        ttk.Button(bottom, text="Export CSV", command=self._export_csv).pack(side="left", padx=6)

        # initialize entries list and build UI
        self.entries = []
        self._build_inputs()

    def _build_inputs(self):
        # clear
        for w in self.inputs_frame.winfo_children():
            w.destroy()
        self.entries = []
        try:
            n = int(self.spin.get())
        except Exception:
            n = 3
        header = tk.Frame(self.inputs_frame, bg="#f7fbff")
        header.pack(fill="x")
        tk.Label(header, text="Hypothesis", bg="#f7fbff", width=18).grid(row=0, column=0)
        tk.Label(header, text="Prior", bg="#f7fbff", width=14).grid(row=0, column=1)
        tk.Label(header, text="Likelihood", bg="#f7fbff", width=14).grid(row=0, column=2)

        for i in range(n):
            row = tk.Frame(self.inputs_frame, bg="#f7fbff")
            row.pack(fill="x", pady=2)
            name = ttk.Entry(row, width=16); name.insert(0, f"H{i+1}"); name.grid(row=0, column=0, padx=6)
            prior = ttk.Entry(row, width=12); prior.insert(0, f"{round(1.0/n,6)}"); prior.grid(row=0, column=1, padx=6)
            like = ttk.Entry(row, width=12); like.insert(0, "0.5"); like.grid(row=0, column=2, padx=6)
            self.entries.append((name, prior, like))

    def _compute(self):
        names = []
        priors = []
        likes = []
        for name_e, prior_e, like_e in self.entries:
            nm = name_e.get().strip() or "H"
            p = parse_prob_value(prior_e.get().strip())
            l = parse_prob_value(like_e.get().strip())
            if p is None or l is None:
                messagebox.showerror("Input error", "Please enter valid numeric probabilities for all hypotheses.")
                return
            names.append(nm)
            priors.append(p)
            likes.append(l)

        total = sum(priors)
        if total == 0:
            messagebox.showerror("Input error", "Sum of priors is zero.")
            return
        if abs(total - 1.0) > 1e-8:
            priors = [p/total for p in priors]

        posteriors, numerators, evidence = bayes_multiple(priors, likes)

        # populate tree
        for r in self.tree.get_children():
            self.tree.delete(r)
        for i, nm in enumerate(names):
            self.tree.insert("", "end", values=(
                nm,
                f"{priors[i]:.8f}",
                f"{likes[i]:.8f}",
                f"{numerators[i]:.8f}",
                f"{posteriors[i]:.8f}"
            ))
        messagebox.showinfo("Computed", f"Posteriors computed. Evidence P(E)={evidence:.8f}")

    def _show_graph(self):
        rows = [self.tree.item(r)['values'] for r in self.tree.get_children()]
        if not rows:
            messagebox.showerror("No data", "Compute posteriors first.")
            return
        # priors in column 1, posteriors in column 4 (0-based)
        priors = [safe_float(r[1], 0.0) for r in rows]
        posteriors = [safe_float(r[4], 0.0) for r in rows]
        labels = [r[0] for r in rows]

        fig = Figure(figsize=(8,4))
        ax = fig.add_subplot(111)
        x = range(len(labels))
        ax.bar([xi-0.2 for xi in x], priors, width=0.35, label='Priors')
        ax.bar([xi+0.2 for xi in x], posteriors, width=0.35, label='Posteriors')
        ax.set_xticks(x)
        ax.set_xticklabels(labels, rotation=30, ha='right')
        ax.set_ylabel('Probability')
        ax.legend()
        win = tk.Toplevel(self)
        win.title("Priors vs Posteriors")
        canvas = FigureCanvasTkAgg(fig, master=win)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    def _export_csv(self):
        rows = [self.tree.item(r)['values'] for r in self.tree.get_children()]
        if not rows:
            messagebox.showerror("No data", "Compute posteriors first.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV","*.csv")])
        if not path:
            return
        try:
            with open(path, "w", newline='') as f:
                writer = csv.writer(f)
                writer.writerow(["Hypothesis","Prior","Likelihood","Numerator","Posterior"])
                for r in rows:
                    writer.writerow(r)
            messagebox.showinfo("Saved", f"CSV saved to {path}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save CSV: {e}")

# ----------------------------
# Examples Page
# ----------------------------

class ExamplesPage(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        set_background(self, "images/bg.jpg")

        panel = tk.Frame(self, bg="#f7fbff")
        panel.place(relx=0.06, rely=0.06, relwidth=0.88, relheight=0.88)

        tk.Label(panel, text="Example Problems and Auto-Fill",
                 font=("Segoe UI", 20, "bold"), bg="#f7fbff", fg="#0b3d91").pack(pady=8)

        tk.Label(panel, text="Choose an example to auto-fill the Calculator or Multi-hypothesis tool:", bg="#f7fbff").pack(pady=8)

        btns = tk.Frame(panel, bg="#f7fbff")
        btns.pack(pady=10)

        ttk.Button(btns, text="Medical Test -> Calculator", command=lambda: self._fill_calculator(controller)).pack(side="left", padx=8)
        ttk.Button(btns, text="Medical Test -> Multi", command=lambda: self._fill_multi(controller)).pack(side="left", padx=8)
        ttk.Button(btns, text="Generate Random Multi (50)", command=lambda: self._gen_random_multi(controller, 50)).pack(side="left", padx=8)

        self.info = tk.StringVar(value="Select an option to load example values.")
        tk.Label(panel, textvariable=self.info, bg="#f7fbff", wraplength=800).pack(pady=12)

    def _fill_calculator(self, controller):
        calc = controller.frames.get("CalculatorPage")
        if not calc:
            return
        # prevalence 1%, sensitivity 95%, false positive 5%
        calc.entry_prior.delete(0, tk.END); calc.entry_prior.insert(0, "1")
        calc.entry_lik_a.delete(0, tk.END); calc.entry_lik_a.insert(0, "95")
        calc.entry_lik_not_a.delete(0, tk.END); calc.entry_lik_not_a.insert(0, "5")
        self.info.set("Calculator filled with medical test example (prevalence=1%, sensitivity=95%, false positive=5%).")
        controller.show_frame("CalculatorPage")

    def _fill_multi(self, controller):
        multi = controller.frames.get("MultiHypothesisPage")
        if not multi:
            return
        # disease / nodisease example from prior conversation
        multi.spin.delete(0, tk.END); multi.spin.insert(0, "2")
        multi._build_inputs()
        entries = multi.entries
        # Disease
        entries[0][0].delete(0, tk.END); entries[0][0].insert(0, "Disease")
        entries[0][1].delete(0, tk.END); entries[0][1].insert(0, "1")
        entries[0][2].delete(0, tk.END); entries[0][2].insert(0, "99")
        # NoDisease
        entries[1][0].delete(0, tk.END); entries[1][0].insert(0, "NoDisease")
        entries[1][1].delete(0, tk.END); entries[1][1].insert(0, "99")
        entries[1][2].delete(0, tk.END); entries[1][2].insert(0, "5")
        self.info.set("Multi-hypothesis medical test loaded. Click Compute Posteriors.")
        controller.show_frame("MultiHypothesisPage")

    def _gen_random_multi(self, controller, n=50):
        """
        Generate a random multi-hypothesis CSV (n rows) and load into MultiHypothesisPage
        Also save to disk in current directory as 'random_multi_n.csv'.
        """
        multi = controller.frames.get("MultiHypothesisPage")
        if not multi:
            return
        multi.spin.delete(0, tk.END); multi.spin.insert(0, str(min(max(2,n), 100)))
        multi._build_inputs()
        entries = multi.entries

        # generate random priors and likelihoods
        raw = [random.random() for _ in range(n)]
        s = sum(raw)
        priors = [r/s for r in raw]
        for i, e in enumerate(entries[:n]):
            e[0].delete(0, tk.END); e[0].insert(0, f"H{i+1}")
            e[1].delete(0, tk.END); e[1].insert(0, f"{priors[i]*100:.6f}")  # as percentage
            e[2].delete(0, tk.END); e[2].insert(0, f"{random.uniform(1,99):.6f}")

        # Save CSV
        path = os.path.join(os.getcwd(), f"random_multi_{n}.csv")
        try:
            with open(path, "w", newline='') as f:
                writer = csv.writer(f)
                writer.writerow(["Hypothesis","Prior","Likelihood"])
                for i in range(n):
                    writer.writerow([f"H{i+1}", f"{priors[i]:.8f}", f"{random.uniform(0.01,0.99):.8f}"])
            self.info.set(f"Random multi-hypothesis CSV generated and saved to {path}. Now go to MultiHypothesis and Compute Posteriors.")
            controller.show_frame("MultiHypothesisPage")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save random CSV: {e}")

# ----------------------------
# Table Page (CSV display + plotting)
# ----------------------------

class TablePage(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        set_background(self, "images/bg.jpg")

        panel = tk.Frame(self, bg="#f7fbff")
        panel.place(relx=0.03, rely=0.03, relwidth=0.94, relheight=0.94)

        tk.Label(panel, text="Table & Visualization", font=("Segoe UI", 18, "bold"), bg="#f7fbff", fg="#0b3d91").pack(pady=8)

        toolbar = tk.Frame(panel, bg="#f7fbff")
        toolbar.pack(fill="x", padx=12, pady=6)
        ttk.Button(toolbar, text="Load CSV", command=self._load_csv).pack(side="left", padx=6)
        ttk.Button(toolbar, text="Clear Table", command=self._clear).pack(side="left", padx=6)
        ttk.Button(toolbar, text="Show Priors vs Posteriors", command=self._show_graph).pack(side="left", padx=6)

        # Treeview for CSV
        self.tree = ttk.Treeview(panel, show='headings')
        self.tree.pack(fill="both", expand=True, padx=12, pady=6)

        self.csv_headers = []
        self.csv_rows = []

    def _load_csv(self):
        path = filedialog.askopenfilename(filetypes=[("CSV files","*.csv"),("All files","*.*")])
        if not path:
            return
        try:
            with open(path, newline='') as f:
                reader = csv.reader(f)
                rows = list(reader)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to read CSV: {e}")
            return
        if not rows:
            messagebox.showerror("Error", "CSV is empty.")
            return
        headers = [h.strip() for h in rows[0]]
        self.csv_headers = headers
        self.csv_rows = rows[1:]
        self.tree.config(columns=headers)
        for h in headers:
            self.tree.heading(h, text=h)
            self.tree.column(h, width=140, anchor="center")
        for r in self.tree.get_children():
            self.tree.delete(r)
        for row in self.csv_rows:
            if len(row) < len(headers):
                row += ['']*(len(headers)-len(row))
            self.tree.insert('', 'end', values=row)
        messagebox.showinfo("Loaded", f"Loaded CSV with {len(self.csv_rows)} rows and {len(self.csv_headers)} columns.")

    def _clear(self):
        for r in self.tree.get_children():
            self.tree.delete(r)
        self.tree.config(columns=())
        self.csv_headers = []
        self.csv_rows = []

    def _find_col(self, keywords):
        """
        Find first header which contains any of the keywords (case-insensitive).
        Returns index or None.
        """
        for idx, h in enumerate(self.csv_headers):
            hl = h.lower()
            for kw in keywords:
                if kw.lower() in hl:
                    return idx
        return None

    def _parse_val_for_plot(self, s):
        return parse_prob_value(s)

    def _show_graph(self):
        if not self.csv_headers or not self.csv_rows:
            messagebox.showerror("Error", "Load a CSV first.")
            return
        prior_idx = self._find_col(['prior'])
        post_idx = self._find_col(['posterior','post'])
        label_idx = self._find_col(['hypothesis','label','name'])
        if prior_idx is None or post_idx is None:
            messagebox.showerror("Error", "CSV must contain 'Prior' and 'Posterior' columns (case-insensitive).")
            return
        priors = []
        posts = []
        labels = []
        for i, row in enumerate(self.csv_rows):
            # guard out-of-range
            if len(row) <= max(prior_idx, post_idx):
                continue
            p = self._parse_val_for_plot(row[prior_idx])
            q = self._parse_val_for_plot(row[post_idx])
            if p is None or q is None:
                continue
            priors.append(p)
            posts.append(q)
            if label_idx is not None and len(row) > label_idx and row[label_idx].strip():
                labels.append(row[label_idx].strip())
            else:
                labels.append(f"R{i+1}")
        if not priors or not posts:
            messagebox.showerror("Error", "No numeric Prior/Posterior values found.")
            return

        fig = Figure(figsize=(9,4))
        ax = fig.add_subplot(111)
        x = range(len(labels))
        ax.bar([xi-0.2 for xi in x], priors, width=0.35, label='Priors')
        ax.bar([xi+0.2 for xi in x], posts, width=0.35, label='Posteriors')
        ax.set_xticks(x)
        ax.set_xticklabels(labels, rotation=35, ha='right')
        ax.set_ylabel('Probability')
        ax.legend()
        ax.set_ylim(0, max(max(priors), max(posts)) * 1.2)

        win = tk.Toplevel(self)
        win.title("Priors vs Posteriors (CSV)")
        canvas = FigureCanvasTkAgg(fig, master=win)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

# ----------------------------
# Visualization Page
# ----------------------------

class VisualizationPage(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        set_background(self, "images/bg.jpg")

        panel = tk.Frame(self, bg="#f7fbff")
        panel.place(relx=0.06, rely=0.06, relwidth=0.88, relheight=0.88)

        tk.Label(panel, text="Visualization Examples", font=("Segoe UI", 20, "bold"), bg="#f7fbff", fg="#0b3d91").pack(pady=12)

        ttk.Button(panel, text="Show Medical Test Update", command=self._show_medical_example).pack(pady=8)
        ttk.Button(panel, text="Show Random Priors vs Posteriors (10)", command=lambda: self._show_random(10)).pack(pady=8)

        self.canvas_holder = tk.Frame(panel, bg="#f7fbff")
        self.canvas_holder.pack(fill="both", expand=True, padx=12, pady=12)

    def _show_medical_example(self):
        # compute update
        P_A = 0.01
        P_B_given_A = 0.95
        P_B_given_notA = 0.05
        P_notA = 1 - P_A
        P_B = (P_B_given_A * P_A) + (P_B_given_notA * P_notA)
        posterior = (P_B_given_A * P_A) / P_B

        fig = Figure(figsize=(6,3))
        ax = fig.add_subplot(111)
        ax.bar(["Prior P(A)", "Posterior P(A|B)"], [P_A, posterior])
        ax.set_ylabel("Probability")
        ax.set_title("Bayesian Update - Medical Test Example")

        # clear previous
        for w in self.canvas_holder.winfo_children():
            w.destroy()
        canvas = FigureCanvasTkAgg(fig, master=self.canvas_holder)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    def _show_random(self, n=10):
        # create some random priors & likelihoods and compute posteriors
        raw = [random.random() for _ in range(n)]
        s = sum(raw)
        priors = [r/s for r in raw]
        likes = [random.uniform(0.01, 0.99) for _ in range(n)]
        posteriors, numerators, evidence = bayes_multiple(priors, likes)

        fig = Figure(figsize=(8,3.5))
        ax = fig.add_subplot(111)
        x = range(n)
        ax.bar([xi-0.2 for xi in x], priors, width=0.35, label="Priors")
        ax.bar([xi+0.2 for xi in x], posteriors, width=0.35, label="Posteriors")
        ax.set_xticks(x)
        ax.set_xticklabels([f"H{i+1}" for i in range(n)], rotation=30, ha="right")
        ax.set_ylabel("Probability")
        ax.legend()
        for w in self.canvas_holder.winfo_children():
            w.destroy()
        canvas = FigureCanvasTkAgg(fig, master=self.canvas_holder)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

# ----------------------------
# Run the application
# ----------------------------

if __name__ == "__main__":
    app = BayesApp()
    app.mainloop()
