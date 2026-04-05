import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import csv
import os
import time
import re
from datetime import datetime, timedelta
import threading
import json

# ====================== CONFIG ======================
AT_USERNAME = "your_africastalking_username"   # <- CHANGE
AT_API_KEY = "your_api_key_here"               # <- CHANGE
SENDER_ID = "Tengecha"
IT_MANAGER_PHONE = "+2547XXXXXXXX"             # <- CHANGE (optional)

CONFIG_FILE = "devices.json"
STUDENTS_CSV = "students.csv"
LOG_DIR = "logs"
# ====================================================

# Lazy-load africas talking so app starts even if not installed
sms = None

def init_sms():
    global sms
    try:
        import africastalking
        africastalking.initialize(AT_USERNAME, AT_API_KEY)
        sms = africastalking.SMS
        return True
    except ImportError:
        return False
    except Exception as e:
        print(f"SMS init error: {e}")
        return False

# Lazy-load ZK library
ZK = None
def load_zk():
    global ZK
    try:
        from zk import ZK as _ZK
        ZK = _ZK
        return True
    except ImportError:
        return False


class TengechaBiometricGUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Tengecha High School Biometric SMS System")
        self.root.geometry("1180x760")
        self.root.minsize(900, 600)

        self.is_dark = False
        self.devices = self.load_devices()
        self.running = False
        self.threads = []
        self.students = self.load_students()
        self.sms_ready = init_sms()
        self.zk_ready = load_zk()

        self.today_log_file = self.get_today_log_file()

        self.create_gui()

        if not self.sms_ready:
            self.log("⚠️  africastalking not installed – SMS disabled. Run: pip install africastalking")
        if not self.zk_ready:
            self.log("⚠️  pyzk not installed – biometric devices disabled. Run: pip install pyzk")

    # ==================== HELPERS ====================

    def get_today_log_file(self):
        os.makedirs(LOG_DIR, exist_ok=True)
        today = datetime.now().strftime("%Y-%m-%d")
        return os.path.join(LOG_DIR, f"attendance_{today}.log")

    def load_devices(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r") as f:
                    return json.load(f)
            except Exception:
                pass
        return [
            {"name": "Main Gate",   "ip": "192.168.0.100"},
            {"name": "Admin Block", "ip": "192.168.0.101"},
        ]

    def save_devices(self):
        with open(CONFIG_FILE, "w") as f:
            json.dump(self.devices, f, indent=2)

    def load_students(self):
        students = {}
        try:
            with open(STUDENTS_CSV, mode='r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    students[row['id']] = {
                        'name':  row['name'],
                        'phone': row.get('parent_phone', ''),
                    }
        except Exception as e:
            print(f"Warning: Could not load students.csv – {e}")
        return students

    # ==================== GUI BUILD ====================

    def create_gui(self):
        style = ttk.Style()
        style.theme_use('clam')

        # ---- Top bar ----
        top_frame = tk.Frame(self.root, bg="#2c3e50")
        top_frame.pack(fill="x")
        tk.Label(
            top_frame,
            text="Tengecha High School  •  Biometric SMS Attendance System",
            font=("Arial", 16, "bold"), fg="white", bg="#2c3e50"
        ).pack(side="left", padx=20, pady=12)

        self.status_label = tk.Label(
            top_frame, text="● IDLE", font=("Arial", 11, "bold"),
            fg="#f39c12", bg="#2c3e50"
        )
        self.status_label.pack(side="left", padx=10)

        self.dark_btn = tk.Button(
            top_frame, text="🌙 Dark Mode",
            command=self.toggle_dark_mode, bg="#34495e", fg="white", bd=0, padx=10
        )
        self.dark_btn.pack(side="right", padx=20, pady=8)

        # ---- Main pane ----
        main_pane = tk.PanedWindow(self.root, orient="horizontal", sashrelief="raised")
        main_pane.pack(fill="both", expand=True, padx=10, pady=10)

        # LEFT – Devices
        left_frame = ttk.LabelFrame(main_pane, text="Biometric Devices", padding=10)
        main_pane.add(left_frame, width=360)

        self.tree = ttk.Treeview(
            left_frame,
            columns=("name", "ip", "status"),
            show="headings", height=12,
        )
        for col, label, w in [("name","Device Name",170), ("ip","IP Address",130), ("status","Status",90)]:
            self.tree.heading(col, text=label)
            self.tree.column(col, width=w)
        self.tree.pack(fill="both", expand=True, pady=5)

        btn_frame = tk.Frame(left_frame)
        btn_frame.pack(pady=8)
        for label, cmd in [("Add Device", self.add_device),
                           ("Edit",        self.edit_device),
                           ("Remove",      self.remove_device)]:
            tk.Button(btn_frame, text=label, command=cmd, width=10).pack(side="left", padx=4)

        # ---- SMS Config shortcut ----
        sms_frame = ttk.LabelFrame(left_frame, text="SMS Gateway Config", padding=8)
        sms_frame.pack(fill="x", pady=(10, 0))

        tk.Label(sms_frame, text="AT Username:").grid(row=0, column=0, sticky="e", padx=4, pady=3)
        self.at_user_var = tk.StringVar(value=AT_USERNAME)
        tk.Entry(sms_frame, textvariable=self.at_user_var, width=22).grid(row=0, column=1, pady=3)

        tk.Label(sms_frame, text="API Key:").grid(row=1, column=0, sticky="e", padx=4, pady=3)
        self.at_key_var = tk.StringVar(value=AT_API_KEY)
        tk.Entry(sms_frame, textvariable=self.at_key_var, width=22, show="*").grid(row=1, column=1, pady=3)

        tk.Button(sms_frame, text="Apply & Re-init SMS",
                  command=self.apply_sms_config, bg="#2980b9", fg="white"
                  ).grid(row=2, column=0, columnspan=2, pady=6, sticky="ew", padx=4)

        # CENTER – Controls
        center_frame = tk.Frame(main_pane)
        main_pane.add(center_frame, width=280)

        self.start_btn = tk.Button(
            center_frame, text="▶  START MONITORING",
            font=("Arial", 12, "bold"), bg="#27ae60", fg="white",
            height=2, command=self.start_monitoring
        )
        self.start_btn.pack(pady=15, fill="x", padx=20)

        self.stop_btn = tk.Button(
            center_frame, text="⏹  STOP MONITORING",
            font=("Arial", 12, "bold"), bg="#e74c3c", fg="white",
            height=2, command=self.stop_monitoring, state="disabled"
        )
        self.stop_btn.pack(pady=6, fill="x", padx=20)

        for label, color, cmd in [
            ("📋  View Today's Attendance",  "#8e44ad", self.view_today_attendance),
            ("📤  Export Date Range to CSV", "#f39c12", self.export_date_range),
            ("👤  Manage Students CSV",       "#16a085", self.open_students_csv),
        ]:
            tk.Button(
                center_frame, text=label, font=("Arial", 10, "bold"),
                bg=color, fg="white", height=2, command=cmd
            ).pack(pady=6, fill="x", padx=20)

        # Test SMS
        test_frame = ttk.LabelFrame(center_frame, text="Send Test SMS", padding=10)
        test_frame.pack(fill="x", padx=20, pady=15)
        tk.Label(test_frame, text="Phone (+2547...):").pack(anchor="w")
        self.test_phone = tk.Entry(test_frame, width=28)
        self.test_phone.pack(pady=4)
        self.test_phone.insert(0, "+2547")
        tk.Button(test_frame, text="Send Test SMS",
                  bg="#3498db", fg="white", command=self.send_test_sms).pack(pady=6, fill="x")

        # RIGHT – Live Log + Search
        right_frame = ttk.LabelFrame(main_pane, text="Live Log & Student Lookup", padding=10)
        main_pane.add(right_frame)

        search_frame = tk.Frame(right_frame)
        search_frame.pack(fill="x", pady=5)
        tk.Label(search_frame, text="Search Student:").pack(side="left")
        self.search_entry = tk.Entry(search_frame, width=28)
        self.search_entry.pack(side="left", padx=8)
        tk.Button(search_frame, text="Search", command=self.search_student).pack(side="left")
        tk.Button(search_frame, text="Clear Log", command=self.clear_log).pack(side="right")

        log_container = tk.Frame(right_frame)
        log_container.pack(fill="both", expand=True)
        self.log_text = tk.Text(
            log_container, height=22, state="disabled",
            font=("Consolas", 10), wrap="word"
        )
        v_sb = ttk.Scrollbar(log_container, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=v_sb.set)
        self.log_text.pack(side="left", fill="both", expand=True)
        v_sb.pack(side="right", fill="y")

        # Color tags for log
        self.log_text.tag_config("ok",    foreground="#27ae60")
        self.log_text.tag_config("warn",  foreground="#f39c12")
        self.log_text.tag_config("error", foreground="#e74c3c")
        self.log_text.tag_config("info",  foreground="#3498db")

        # Bottom status bar
        self.statusbar = tk.Label(
            self.root, text="Ready", bd=1, relief="sunken",
            anchor="w", font=("Arial", 9)
        )
        self.statusbar.pack(side="bottom", fill="x")

        self.refresh_device_list()
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.apply_theme()

    # ==================== THEME ====================

    def toggle_dark_mode(self):
        self.is_dark = not self.is_dark
        self.apply_theme()

    def apply_theme(self):
        if self.is_dark:
            bg, fg, tbg = "#1e272e", "#ecf0f1", "#2d3436"
            self.dark_btn.config(text="☀  Light Mode")
        else:
            bg, fg, tbg = "#f0f0f0", "#2c3e50", "#ffffff"
            self.dark_btn.config(text="🌙 Dark Mode")
        self.root.configure(bg=bg)
        self.log_text.configure(bg=tbg, fg=fg)

    # ==================== LOGGING ====================

    def log(self, message, tag=""):
        self.log_text.config(state="normal")
        timestamp = datetime.now().strftime("%H:%M:%S")
        full_msg = f"[{timestamp}] {message}\n"
        if tag:
            self.log_text.insert("end", full_msg, tag)
        else:
            self.log_text.insert("end", full_msg)
        self.log_text.see("end")
        self.log_text.config(state="disabled")
        self.statusbar.config(text=message[:120])

        try:
            with open(self.today_log_file, "a", encoding="utf-8") as f:
                f.write(full_msg)
        except Exception:
            pass

    def clear_log(self):
        self.log_text.config(state="normal")
        self.log_text.delete("1.0", tk.END)
        self.log_text.config(state="disabled")

    # ==================== DEVICES ====================

    def refresh_device_list(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for dev in self.devices:
            self.tree.insert("", "end", values=(dev["name"], dev["ip"], "Idle"))

    def update_device_status(self, ip, status):
        for item in self.tree.get_children():
            vals = self.tree.item(item, "values")
            if vals[1] == ip:
                self.tree.item(item, values=(vals[0], vals[1], status))
                break

    # ==================== MONITORING ====================

    def start_monitoring(self):
        if not self.zk_ready:
            messagebox.showerror("Missing Library",
                "pyzk is not installed.\nRun: pip install pyzk\nthen restart the app.")
            return
        if not self.devices:
            messagebox.showwarning("No Devices", "Add at least one biometric device first.")
            return
        self.running = True
        self.start_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.status_label.config(text="● MONITORING", fg="#27ae60")
        self.log("🚀 Biometric monitoring started", "ok")

        for dev in self.devices:
            t = threading.Thread(target=self.device_worker, args=(dev,), daemon=True)
            t.start()
            self.threads.append(t)

    def stop_monitoring(self):
        self.running = False
        self.start_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        self.status_label.config(text="● IDLE", fg="#f39c12")
        self.log("⏹ Monitoring stopped", "warn")

    def device_worker(self, device):
        while self.running:
            self.root.after(0, self.update_device_status, device["ip"], "Connecting…")
            try:
                conn = ZK(device["ip"], port=4370, timeout=10, force_udp=True, ommit_ping=True).connect()
                self.root.after(0, self.log, f"✅ {device['name']} ONLINE", "ok")
                self.root.after(0, self.update_device_status, device["ip"], "Online")

                for attendance in conn.live_capture():
                    if not self.running or attendance is None:
                        continue
                    self.process_attendance(attendance, device["name"])

                try:
                    conn.disconnect()
                except Exception:
                    pass
            except Exception as e:
                self.root.after(0, self.log, f"⚠️ {device['name']} OFFLINE – {str(e)[:80]}", "error")
                self.root.after(0, self.update_device_status, device["ip"], "Offline")
            time.sleep(5)
        self.root.after(0, self.update_device_status, device["ip"], "Idle")

    def process_attendance(self, attendance, device_name):
        user_id = str(attendance.user_id)
        student = self.students.get(user_id)
        student_name = student['name'] if student else "Unknown Student"
        parent_phone = student.get('phone') if student else None
        status = "IN" if getattr(attendance, 'status', 0) == 0 else "OUT"

        self.root.after(0, self.log,
            f"📍 {device_name} → {student_name} (ID: {user_id}) checked {status}", "info")

        if parent_phone and self.sms_ready and sms:
            msg = (f"Tengecha High: {student_name} checked {status} at "
                   f"{datetime.now().strftime('%H:%M')}. Have a good day.")
            try:
                sms.send(msg, [parent_phone], SENDER_ID)
                self.root.after(0, self.log, f"📤 SMS sent → parent of {student_name}", "ok")
            except Exception as e:
                self.root.after(0, self.log, f"❌ SMS failed for {student_name}: {e}", "error")
        elif not parent_phone:
            self.root.after(0, self.log, f"ℹ️  No parent phone for {student_name}", "warn")

    # ==================== SMS CONFIG ====================

    def apply_sms_config(self):
        global AT_USERNAME, AT_API_KEY, sms
        AT_USERNAME = self.at_user_var.get().strip()
        AT_API_KEY  = self.at_key_var.get().strip()
        ok = init_sms()
        if ok:
            self.log("✅ SMS gateway re-initialised successfully", "ok")
        else:
            self.log("❌ SMS init failed – check credentials", "error")

    def send_test_sms(self):
        if not self.sms_ready or sms is None:
            messagebox.showerror("SMS Not Ready",
                "africastalking is not installed or credentials are invalid.\n"
                "Use 'Apply & Re-init SMS' after entering valid credentials.")
            return
        phone = self.test_phone.get().strip()
        if not phone or phone == "+2547":
            messagebox.showwarning("Input Required", "Please enter a valid phone number.")
            return
        try:
            msg = ("Test SMS from Tengecha High School Biometric System. "
                   "If you received this, the SMS gateway is working correctly.")
            sms.send(msg, [phone], SENDER_ID)
            messagebox.showinfo("Success", f"Test SMS sent to {phone}")
            self.log(f"📤 Test SMS sent to {phone}", "ok")
        except Exception as e:
            messagebox.showerror("Failed", f"Test SMS failed:\n{e}")
            self.log(f"❌ Test SMS failed: {e}", "error")

    # ==================== STUDENT MANAGEMENT ====================

    def search_student(self):
        query = self.search_entry.get().strip().lower()
        if not query:
            messagebox.showwarning("Input Required", "Enter a name or ID to search.")
            return
        results = [
            f"ID: {uid}  |  Name: {d['name']}  |  Phone: {d.get('phone') or 'No phone'}"
            for uid, d in self.students.items()
            if query in uid.lower() or query in d['name'].lower()
        ]
        if results:
            messagebox.showinfo("Search Results",
                "\n".join(results[:20]) + (f"\n…{len(results)-20} more" if len(results) > 20 else ""))
        else:
            messagebox.showinfo("No Results", f"No student found matching '{query}'.")

    def open_students_csv(self):
        if os.path.exists(STUDENTS_CSV):
            try:
                os.startfile(STUDENTS_CSV)          # Windows
            except Exception:
                messagebox.showinfo("File Location",
                    f"students.csv is at:\n{os.path.abspath(STUDENTS_CSV)}")
        else:
            # Create a sample CSV
            with open(STUDENTS_CSV, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["id", "name", "parent_phone"])
                w.writerow(["1001", "Jane Wanjiku", "+254712345678"])
                w.writerow(["1002", "John Kamau",  "+254723456789"])
            messagebox.showinfo("Created",
                f"Sample students.csv created.\nEdit it, then restart the app.\n\nPath: {os.path.abspath(STUDENTS_CSV)}")
            try:
                os.startfile(STUDENTS_CSV)
            except Exception:
                pass

    # ==================== LOG VIEWER ====================

    def view_today_attendance(self):
        if not os.path.exists(self.today_log_file):
            messagebox.showinfo("No Data",
                f"No attendance records for today.\nFile: {self.today_log_file}")
            return

        log_win = tk.Toplevel(self.root)
        log_win.title(f"Today's Attendance – {datetime.now().strftime('%Y-%m-%d')}")
        log_win.geometry("1050x720")

        search_frame = tk.Frame(log_win)
        search_frame.pack(fill="x", padx=10, pady=8)
        tk.Label(search_frame, text="Filter:").pack(side="left")
        self.log_search_var = tk.StringVar()
        self.log_search_entry = tk.Entry(search_frame, textvariable=self.log_search_var, width=50)
        self.log_search_entry.pack(side="left", padx=8, fill="x", expand=True)
        self.log_search_entry.bind("<KeyRelease>", lambda e: self.highlight_log_search())
        tk.Button(search_frame, text="Clear",
                  command=self.clear_log_filter).pack(side="left", padx=5)

        text_frame = tk.Frame(log_win)
        text_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.log_viewer_text = tk.Text(text_frame, font=("Consolas", 10), wrap="word")
        v = ttk.Scrollbar(text_frame, orient="vertical", command=self.log_viewer_text.yview)
        self.log_viewer_text.configure(yscrollcommand=v.set)
        self.log_viewer_text.pack(side="left", fill="both", expand=True)
        v.pack(side="right", fill="y")

        self.refresh_log_viewer()
        self._auto_refresh_id = log_win.after(3000, lambda: self._auto_refresh(log_win))
        log_win.protocol("WM_DELETE_WINDOW", lambda: self._close_log_viewer(log_win))

    def refresh_log_viewer(self):
        if not hasattr(self, 'log_viewer_text') or not self.log_viewer_text.winfo_exists():
            return
        try:
            with open(self.today_log_file, "r", encoding="utf-8") as f:
                content = f.read()
        except Exception as e:
            content = f"Error reading log: {e}"
        self.log_viewer_text.config(state="normal")
        self.log_viewer_text.delete("1.0", tk.END)
        self.log_viewer_text.insert("1.0", content)
        self.log_viewer_text.config(state="disabled")
        if hasattr(self, 'log_search_var') and self.log_search_var.get().strip():
            self.highlight_log_search()

    def _auto_refresh(self, window):
        if window.winfo_exists():
            self.refresh_log_viewer()
            self._auto_refresh_id = window.after(3000, lambda: self._auto_refresh(window))

    def highlight_log_search(self):
        if not hasattr(self, 'log_viewer_text'):
            return
        term = self.log_search_var.get().strip()
        self.log_viewer_text.tag_remove("highlight", "1.0", tk.END)
        if not term:
            return
        self.log_viewer_text.tag_config("highlight", background="#ffff00", foreground="black")
        idx = "1.0"
        while True:
            idx = self.log_viewer_text.search(term, idx, nocase=True, stopindex=tk.END)
            if not idx:
                break
            end_idx = f"{idx}+{len(term)}c"
            self.log_viewer_text.tag_add("highlight", idx, end_idx)
            idx = end_idx

    def clear_log_filter(self):
        if hasattr(self, 'log_search_var'):
            self.log_search_var.set("")
        if hasattr(self, 'log_viewer_text'):
            self.log_viewer_text.tag_remove("highlight", "1.0", tk.END)

    def _close_log_viewer(self, window):
        if hasattr(self, '_auto_refresh_id'):
            try:
                window.after_cancel(self._auto_refresh_id)
            except Exception:
                pass
        window.destroy()

    # ==================== LOG PARSING ====================

    def parse_log_line(self, line):
        match = re.search(
            r'\[(\d{2}:\d{2}:\d{2})\] 📍 (.*?) → (.*?) \(ID: (.*?)\) checked (IN|OUT)', line
        )
        if not match:
            return None
        ts, device, name, uid, status = match.groups()
        return {
            'Timestamp':    ts,
            'Device':       device,
            'Student Name': name,
            'Student ID':   uid,
            'Status':       status,
            'SMS Status':   "Sent" if "sms sent" in line.lower() else
                            ("Failed" if "sms failed" in line.lower() else "No Phone"),
        }

    # ==================== CSV EXPORT ====================

    def export_date_range(self):
        export_win = tk.Toplevel(self.root)
        export_win.title("Export Attendance")
        export_win.geometry("460x340")
        export_win.resizable(False, False)

        tk.Label(export_win, text="Export Attendance to CSV",
                 font=("Arial", 14, "bold")).pack(pady=15)

        df = tk.Frame(export_win)
        df.pack(pady=10)
        today_str = datetime.now().strftime("%Y-%m-%d")

        tk.Label(df, text="From (YYYY-MM-DD):").grid(row=0, column=0, sticky="e", padx=10, pady=6)
        self.from_date_entry = tk.Entry(df, width=14)
        self.from_date_entry.grid(row=0, column=1, padx=10)
        self.from_date_entry.insert(0, today_str)

        tk.Label(df, text="To (YYYY-MM-DD):").grid(row=1, column=0, sticky="e", padx=10, pady=6)
        self.to_date_entry = tk.Entry(df, width=14)
        self.to_date_entry.grid(row=1, column=1, padx=10)
        self.to_date_entry.insert(0, today_str)

        qf = tk.Frame(export_win)
        qf.pack(pady=8)
        tk.Button(qf, text="Today",       width=11, command=lambda: self._quick_dates(0)).pack(side="left", padx=4)
        tk.Button(qf, text="Last 7 Days", width=11, command=lambda: self._quick_dates(7)).pack(side="left", padx=4)
        tk.Button(qf, text="Last 30 Days",width=11, command=lambda: self._quick_dates(30)).pack(side="left", padx=4)

        def do_export():
            try:
                from_d = datetime.strptime(self.from_date_entry.get().strip(), "%Y-%m-%d").date()
                to_d   = datetime.strptime(self.to_date_entry.get().strip(), "%Y-%m-%d").date()
            except ValueError:
                messagebox.showerror("Invalid Date", "Use format YYYY-MM-DD"); return
            if from_d > to_d:
                messagebox.showerror("Invalid Range", "From date must be before To date"); return

            rows, cur = [], from_d
            while cur <= to_d:
                lf = os.path.join(LOG_DIR, f"attendance_{cur.strftime('%Y-%m-%d')}.log")
                if os.path.exists(lf):
                    try:
                        with open(lf, "r", encoding="utf-8") as f:
                            for line in f:
                                p = self.parse_log_line(line.strip())
                                if p:
                                    p['Date'] = cur.strftime("%Y-%m-%d")
                                    rows.append(p)
                    except Exception:
                        pass
                cur += timedelta(days=1)

            if not rows:
                messagebox.showinfo("No Data", "No records found in that date range."); return

            fp = filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[("CSV files", "*.csv")],
                initialfile=f"tengecha_attendance_{from_d}_to_{to_d}.csv",
            )
            if not fp:
                return
            with open(fp, "w", newline="", encoding="utf-8") as f:
                fields = ["Date", "Timestamp", "Device", "Student Name", "Student ID", "Status", "SMS Status"]
                w = csv.DictWriter(f, fieldnames=fields)
                w.writeheader()
                w.writerows(rows)
            messagebox.showinfo("Exported", f"Saved {len(rows)} records to:\n{fp}")
            export_win.destroy()

        tk.Button(export_win, text="EXPORT TO CSV", bg="#27ae60", fg="white",
                  font=("Arial", 11, "bold"), height=2, command=do_export
                  ).pack(pady=20, fill="x", padx=40)

    def _quick_dates(self, days_back):
        to_d   = datetime.now().date()
        from_d = to_d - timedelta(days=days_back)
        for entry, d in [(self.from_date_entry, from_d), (self.to_date_entry, to_d)]:
            entry.delete(0, tk.END)
            entry.insert(0, d.strftime("%Y-%m-%d"))

    # ==================== DEVICE CRUD ====================

    def add_device(self):
        self._device_window(None)

    def edit_device(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Select Device", "Select a device to edit."); return
        self._device_window(self.tree.index(sel[0]))

    def remove_device(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Select Device", "Select a device to remove."); return
        if messagebox.askyesno("Confirm", "Remove this device?"):
            del self.devices[self.tree.index(sel[0])]
            self.save_devices()
            self.refresh_device_list()

    def _device_window(self, index):
        win = tk.Toplevel(self.root)
        win.title("Device")
        win.geometry("380x200")
        win.resizable(False, False)

        tk.Label(win, text="Device Name:").pack(pady=(15, 3))
        name_e = tk.Entry(win, width=38); name_e.pack()
        tk.Label(win, text="IP Address:").pack(pady=(8, 3))
        ip_e   = tk.Entry(win, width=38); ip_e.pack()

        if index is not None:
            name_e.insert(0, self.devices[index]["name"])
            ip_e.insert(0,   self.devices[index]["ip"])

        def save():
            n, ip = name_e.get().strip(), ip_e.get().strip()
            if not n or not ip:
                messagebox.showerror("Error", "Both fields are required."); return
            if index is None:
                self.devices.append({"name": n, "ip": ip})
            else:
                self.devices[index] = {"name": n, "ip": ip}
            self.save_devices()
            self.refresh_device_list()
            win.destroy()

        tk.Button(win, text="Save Device", bg="#27ae60", fg="white",
                  command=save, height=2).pack(pady=15)

    # ==================== EXIT ====================

    def on_closing(self):
        if messagebox.askokcancel("Exit", "Stop monitoring and close?"):
            self.running = False
            time.sleep(0.3)
            self.root.destroy()

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    os.makedirs(LOG_DIR, exist_ok=True)
    app = TengechaBiometricGUI()
    app.run()
