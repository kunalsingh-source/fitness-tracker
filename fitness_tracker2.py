from dataclasses import dataclass
from datetime import datetime
import csv
import os
import pandas as pd
import matplotlib.pyplot as plt

import tkinter as tk
from tkinter import ttk, messagebox

CSV_FILE = "user_reports.csv"

@dataclass
class User:
    name: str
    age: int
    gender: str        # 'male' or 'female'
    weight_kg: float
    height_cm: float
    activity_level: str  # 'sedentary','light','moderate','active','very active'
    water_today_l: float = 0.0

    def bmi(self) -> float:
        h_m = self.height_cm / 100.0
        if h_m <= 0:
            return 0.0
        return round(self.weight_kg / (h_m * h_m), 2)

    def bmr(self) -> float:
        # Mifflin-St Jeor Equation
        if self.gender.lower().startswith('m'):
            bmr_val = 10 * self.weight_kg + 6.25 * self.height_cm - 5 * self.age + 5
        else:
            bmr_val = 10 * self.weight_kg + 6.25 * self.height_cm - 5 * self.age - 161
        return round(bmr_val, 1)

    def activity_factor(self) -> float:
        lvl = self.activity_level.lower()
        mapping = {
            'sedentary': 1.2,
            'light': 1.375,
            'moderate': 1.55,
            'active': 1.725,
            'very active': 1.9
        }
        return mapping.get(lvl, 1.2)

    def tdee(self) -> float:
        return round(self.bmr() * self.activity_factor(), 1)

    def calorie_target(self, goal: str = "maintain") -> float:
        base = self.tdee()
        if goal == "maintain":
            return base
        elif goal == "lose":
            return max(1200, base - 500)
        elif goal == "lose_strict":
            return max(1200, base - 750)
        elif goal == "gain":
            return base + 300
        else:
            return base

    def hydration_needed_l(self) -> float:
        return round(self.weight_kg * 0.035, 2)

    def estimated_steps(self) -> int:
        lvl = self.activity_level.lower()
        mapping = {
            'sedentary': 3000,
            'light': 6000,
            'moderate': 8000,
            'active': 10000,
            'very active': 12000
        }
        return mapping.get(lvl, 3000)

    def to_record(self, goal="maintain") -> dict:
        now = datetime.now()
        return {
            "timestamp": now.isoformat(),
            "date": now.date().isoformat(),
            "name": self.name,
            "age": self.age,
            "gender": self.gender,
            "weight_kg": self.weight_kg,
            "height_cm": self.height_cm,
            "activity_level": self.activity_level,
            "water_today_l": self.water_today_l,
            "bmi": self.bmi(),
            "bmr": self.bmr(),
            "tdee": self.tdee(),
            "calorie_target": self.calorie_target(goal),
            "hydration_needed_l": self.hydration_needed_l(),
            "estimated_steps": self.estimated_steps(),
            "goal": goal
        }

def ensure_csv_exists():
    if not os.path.exists(CSV_FILE):
        with open(CSV_FILE, mode="w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=[
                "timestamp","date","name","age","gender","weight_kg","height_cm","activity_level",
                "water_today_l","bmi","bmr","tdee","calorie_target","hydration_needed_l","estimated_steps","goal"
            ])
            writer.writeheader()

def append_report_to_csv(record: dict):
    ensure_csv_exists()
    with open(CSV_FILE, mode="a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(record.keys()))
        writer.writerow(record)

def plot_user_history(name: str, days: int = 14):
    if not os.path.exists(CSV_FILE):
        messagebox.showinfo("Info", "No records yet to plot.")
        return

    df = pd.read_csv(CSV_FILE, parse_dates=["timestamp", "date"])
    df_user = df[df['name'].str.lower() == name.lower()].copy()
    if df_user.empty:
        messagebox.showinfo("Info", f"No records found for user '{name}' to plot.")
        return

    df_user['date_only'] = df_user['date'].dt.date
    df_daily = df_user.sort_values('timestamp').groupby('date_only').last().reset_index()
    df_daily = df_daily.tail(days)

    if df_daily.empty:
        messagebox.showinfo("Info", "Not enough data to plot.")
        return

    # combined plot for calories and hydration
    plt.figure(figsize=(8, 4))
    plt.plot(df_daily['date_only'], df_daily['calorie_target'], marker='o', label='Calorie Target')
    plt.plot(df_daily['date_only'], df_daily['hydration_needed_l'], marker='s', label='Hydration Needed (L)')
    plt.title(f"{name} - Calorie Target & Hydration (last {len(df_daily)} days)")
    plt.xlabel("Date")
    plt.ylabel("Value")
    plt.grid(True)
    plt.legend()
    plt.tight_layout()
    plt.show()

# ---------- SIMPLE TKINTER UI ----------

def run_ui():
    root = tk.Tk()
    root.title("Simple Health Tracker")
    root.geometry("500x550")

    # Variables
    name_var = tk.StringVar()
    age_var = tk.StringVar()
    gender_var = tk.StringVar(value="male")
    weight_var = tk.StringVar()
    height_var = tk.StringVar()
    activity_var = tk.StringVar(value="sedentary")
    water_var = tk.StringVar(value="0.0")
    goal_var = tk.StringVar(value="maintain")

    # Grid helper
    def add_row(label, widget, row):
        tk.Label(root, text=label).grid(row=row, column=0, sticky="w", padx=10, pady=5)
        widget.grid(row=row, column=1, sticky="ew", padx=10, pady=5)

    # Inputs
    add_row("Name:", tk.Entry(root, textvariable=name_var), 0)
    add_row("Age (years):", tk.Entry(root, textvariable=age_var), 1)
    add_row("Gender:", ttk.Combobox(root, textvariable=gender_var, values=["male", "female"], state="readonly"), 2)
    add_row("Weight (kg):", tk.Entry(root, textvariable=weight_var), 3)
    add_row("Height (cm):", tk.Entry(root, textvariable=height_var), 4)

    add_row("Activity level:", ttk.Combobox(
        root, textvariable=activity_var,
        values=["sedentary", "light", "moderate", "active", "very active"],
        state="readonly"
    ), 5)

    add_row("Water today (L):", tk.Entry(root, textvariable=water_var), 6)

    add_row("Goal:", ttk.Combobox(
        root, textvariable=goal_var,
        values=["maintain", "lose", "lose_strict", "gain"],
        state="readonly"
    ), 7)

    # Results box
    tk.Label(root, text="Daily Report:").grid(row=8, column=0, sticky="nw", padx=10, pady=5)
    result_box = tk.Text(root, height=10, width=40)
    result_box.grid(row=8, column=1, padx=10, pady=5, sticky="nsew")

    root.grid_columnconfigure(1, weight=1)
    root.grid_rowconfigure(8, weight=1)

    def generate_report():
        try:
            name = name_var.get().strip() or "User"
            age = int(age_var.get()) if age_var.get() else 30
            gender = gender_var.get().strip().lower() or "male"
            weight = float(weight_var.get()) if weight_var.get() else 70.0
            height = float(height_var.get()) if height_var.get() else 170.0
            activity = activity_var.get().strip().lower() or "sedentary"
            water = float(water_var.get()) if water_var.get() else 0.0
            goal = goal_var.get().strip().lower() or "maintain"
        except ValueError:
            messagebox.showerror("Input Error", "Please enter valid numeric values for age, weight, height, and water.")
            return

        user = User(
            name=name,
            age=age,
            gender=gender,
            weight_kg=weight,
            height_cm=height,
            activity_level=activity,
            water_today_l=water
        )

        bmi_v = user.bmi()
        bmr_v = user.bmr()
        tdee_v = user.tdee()
        calorie_v = user.calorie_target(goal)
        hydration_v = user.hydration_needed_l()
        steps_v = user.estimated_steps()
        remaining_water = round(max(0.0, hydration_v - user.water_today_l), 2)

        # Display in text box
        result_box.delete("1.0", tk.END)
        result_box.insert(tk.END, f"Name: {user.name}\n")
        result_box.insert(tk.END, f"Date: {datetime.now().date().isoformat()}\n")
        result_box.insert(tk.END, f"BMI: {bmi_v}\n")
        result_box.insert(tk.END, f"BMR: {bmr_v} kcal/day\n")
        result_box.insert(tk.END, f"TDEE (maintenance): {tdee_v} kcal/day\n")
        result_box.insert(tk.END, f"Calorie target ({goal}): {calorie_v} kcal/day\n")
        result_box.insert(tk.END, f"Estimated steps: {steps_v} steps/day\n")
        result_box.insert(tk.END, f"Hydration needed: {hydration_v} L/day\n")
        result_box.insert(tk.END, f"Water consumed today: {user.water_today_l} L\n")
        result_box.insert(tk.END, f"Remaining water: {remaining_water} L\n")

        # Save to CSV
        record = user.to_record(goal)
        append_report_to_csv(record)
        messagebox.showinfo("Saved", f"Report saved to {CSV_FILE}")

    def show_history():
        name = name_var.get().strip() or "User"
        plot_user_history(name, days=14)

    # Buttons
    btn_frame = tk.Frame(root)
    btn_frame.grid(row=9, column=0, columnspan=2, pady=10)

    tk.Button(btn_frame, text="Generate Report", command=generate_report).pack(side="left", padx=10)
    tk.Button(btn_frame, text="Show History Plot", command=show_history).pack(side="left", padx=10)

    root.mainloop()

if __name__ == "__main__":
    run_ui()

