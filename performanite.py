#!/usr/bin/env python3
"""
Performanite - Performance Improvement Program
A tool to manage running applications for optimal gaming performance.
"""

import tkinter as tk
from tkinter import ttk, messagebox
import json
import os
import subprocess
import psutil
import sys

class PerformaniteApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Performanite")
        self.root.geometry("900x600")
        
        # Configuration
        self.config_file = "performanite_config.json"
        self.whitelisted_apps = []
        self.closed_processes = []  # Track processes closed by gaming mode
        
        # Create notebook for tabs
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Create tabs
        self.whitelist_tab = ttk.Frame(self.notebook)
        self.mode_tab = ttk.Frame(self.notebook)
        
        # Add tabs to notebook (Mode tab starts disabled)
        self.notebook.add(self.whitelist_tab, text="Whitelist")
        self.notebook.add(self.mode_tab, text="Mode", state='disabled')
        
        # Initialize UI components
        self.setup_whitelist_tab()
        self.setup_mode_tab()
        
        # Load saved configuration
        self.load_config()
    
    def setup_whitelist_tab(self):
        """Setup the Whitelist tab UI"""
        # Title
        title_label = ttk.Label(
            self.whitelist_tab, 
            text="Select Applications to Keep Running",
            font=('Helvetica', 16, 'bold')
        )
        title_label.pack(pady=20)
        
        # Instructions
        instructions = ttk.Label(
            self.whitelist_tab,
            text="Check the boxes next to applications you want to remain running during Gaming Mode.\n"
                 "Uncheck applications you want to close automatically.",
            justify='center'
        )
        instructions.pack(pady=10)
        
        # Frame for process list with scrollbar
        list_frame = ttk.Frame(self.whitelist_tab)
        list_frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        # Canvas and scrollbar for scrollable list
        self.canvas = tk.Canvas(list_frame, highlightthickness=0)
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = ttk.Frame(self.canvas)
        
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        
        self.canvas_window = self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)
        
        scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        
        # Bind canvas resize
        self.canvas.bind("<Configure>", self.on_canvas_configure)
        
        # Checkbox dictionary to store app states
        self.app_checkboxes = {}
        
        # Refresh button
        refresh_btn = ttk.Button(
            self.whitelist_tab,
            text="🔄 Refresh Application List",
            command=self.refresh_process_list
        )
        refresh_btn.pack(pady=10)
        
        # Save button
        save_btn = ttk.Button(
            self.whitelist_tab,
            text="💾 Save Selection & Unlock Mode Tab",
            command=self.save_selection,
            style='Accent.TButton'
        )
        save_btn.pack(pady=10)
        
        # Status label
        self.whitelist_status = ttk.Label(self.whitelist_tab, text="", foreground="green")
        self.whitelist_status.pack(pady=5)
        
        # Initial load of processes
        self.refresh_process_list()
    
    def on_canvas_configure(self, event):
        """Adjust scrollable frame width to match canvas"""
        self.canvas.itemconfig(self.canvas_window, width=event.width)
    
    def get_running_processes(self):
        """Get list of running user applications"""
        processes = []
        current_pid = os.getpid()
        
        for proc in psutil.process_iter(['pid', 'name', 'username']):
            try:
                info = proc.info
                # Skip system processes and our own process
                if (info['pid'] == current_pid or 
                    info['pid'] == 0 or
                    info.get('username') is None):
                    continue
                
                # Filter out obvious system processes
                system_processes = ['System', 'Idle', 'svchost.exe', 'services.exe', 
                                  'lsass.exe', 'csrss.exe', 'wininit.exe']
                if info['name'] in system_processes:
                    continue
                
                processes.append({
                    'pid': info['pid'],
                    'name': info['name']
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        
        # Sort by name
        processes.sort(key=lambda x: x['name'].lower())
        return processes
    
    def refresh_process_list(self):
        """Refresh the list of running processes"""
        # Clear existing checkboxes
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()
        self.app_checkboxes.clear()
        
        processes = self.get_running_processes()
        
        if not processes:
            label = ttk.Label(self.scrollable_frame, text="No user applications detected.")
            label.pack(pady=20)
            return
        
        # Create checkboxes for each process
        for proc in processes:
            var = tk.BooleanVar(value=True)  # Default to checked
            checkbox = ttk.Checkbutton(
                self.scrollable_frame,
                text=f"{proc['name']} (PID: {proc['pid']})",
                variable=var
            )
            checkbox.pack(anchor='w', padx=20, pady=2)
            self.app_checkboxes[proc['name']] = {
                'variable': var,
                'pid': proc['pid']
            }
    
    def save_selection(self):
        """Save the selected whitelist and unlock the Mode tab"""
        # Get selected applications
        selected = [
            name for name, data in self.app_checkboxes.items()
            if data['variable'].get()
        ]
        
        if not selected:
            messagebox.showwarning(
                "Warning",
                "You must select at least one application to keep running!"
            )
            return
        
        # Save to config file
        self.whitelisted_apps = selected
        self.save_config()
        
        # Unlock the Mode tab
        self.notebook.tab(1, state='normal')
        self.notebook.select(1)  # Switch to Mode tab
        
        self.whitelist_status.config(text="✓ Selection saved! Mode tab unlocked.")
        messagebox.showinfo(
            "Success",
            f"Saved {len(selected)} application(s) to whitelist.\n"
            "The Mode tab is now unlocked!"
        )
    
    def setup_mode_tab(self):
        """Setup the Mode tab UI"""
        # Title
        title_label = ttk.Label(
            self.mode_tab,
            text="Performance Mode Control",
            font=('Helvetica', 16, 'bold')
        )
        title_label.pack(pady=30)
        
        # Info label
        info_label = ttk.Label(
            self.mode_tab,
            text="Choose your performance mode",
            justify='center'
        )
        info_label.pack(pady=10)
        
        # Frame for buttons
        button_frame = ttk.Frame(self.mode_tab)
        button_frame.pack(pady=40)
        
        # Gaming Mode button
        self.gaming_btn = ttk.Button(
            button_frame,
            text="🎮 Gaming Mode",
            command=self.activate_gaming_mode,
            style='Accent.TButton'
        )
        self.gaming_btn.pack(padx=20, pady=20, ipadx=20, ipady=10)
        
        # Normal Mode button
        self.normal_btn = ttk.Button(
            button_frame,
            text="🖥️ Normal Mode",
            command=self.activate_normal_mode
        )
        self.normal_btn.pack(padx=20, pady=20, ipadx=20, ipady=10)
        
        # Status display
        self.mode_status = ttk.Label(
            self.mode_tab,
            text="Current Mode: Normal",
            font=('Helvetica', 12),
            foreground="blue"
        )
        self.mode_status.pack(pady=20)
        
        # Process status
        self.process_status = ttk.Label(
            self.mode_tab,
            text="",
            wraplength=600,
            justify='center'
        )
        self.process_status.pack(pady=10)
    
    def activate_gaming_mode(self):
        """Close all non-whitelisted applications"""
        if not self.whitelisted_apps:
            messagebox.showwarning(
                "Warning",
                "No whitelist configured! Please configure the whitelist first."
            )
            return
        
        confirm = messagebox.askyesno(
            "Confirm Gaming Mode",
            "This will close all applications not in your whitelist.\n"
            "Make sure you've saved any work!\n\nContinue?"
        )
        
        if not confirm:
            return
        
        closed_count = 0
        self.closed_processes = []
        
        for proc in psutil.process_iter(['pid', 'name']):
            try:
                proc_name = proc.info['name']
                # Close if not whitelisted and not a critical system process
                if (proc_name not in self.whitelisted_apps and 
                    not self.is_system_critical(proc)):
                    proc.terminate()
                    self.closed_processes.append(proc_name)
                    closed_count += 1
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        
        self.mode_status.config(text="Current Mode: 🎮 Gaming Mode", foreground="red")
        self.process_status.config(
            text=f"Closed {closed_count} non-essential application(s).\n"
                 f"Games should now have maximum resources available!"
        )
        
        messagebox.showinfo(
            "Gaming Mode Activated",
            f"Gaming Mode activated!\n"
            f"Closed {closed_count} application(s) not in your whitelist.\n"
            "Enjoy your game!"
        )
    
    def activate_normal_mode(self):
        """Reopen previously closed applications"""
        if not self.closed_processes:
            messagebox.showinfo(
                "Normal Mode",
                "Already in Normal Mode.\n"
                "No applications were closed by Gaming Mode."
            )
            self.mode_status.config(text="Current Mode: Normal", foreground="blue")
            self.process_status.config(text="")
            return
        
        reopened_count = 0
        for proc_name in set(self.closed_processes):  # Use set to avoid duplicates
            try:
                # Try to start the application
                if sys.platform == 'win32':
                    subprocess.Popen(proc_name, shell=True)
                else:
                    subprocess.Popen([proc_name])
                reopened_count += 1
            except Exception:
                # Some processes might not be directly executable
                pass
        
        self.closed_processes = []
        self.mode_status.config(text="Current Mode: Normal", foreground="blue")
        self.process_status.config(
            text=f"Reopened {reopened_count} application(s).\n"
                 "Back to normal operation mode."
        )
        
        messagebox.showinfo(
            "Normal Mode Activated",
            f"Normal Mode activated!\n"
            f"Attempted to reopen {reopened_count} application(s)."
        )
    
    def is_system_critical(self, proc):
        """Check if a process is critical and shouldn't be terminated"""
        critical_processes = [
            'explorer.exe', 'taskmgr.exe', 'performanite', 'python',
            'dwm.exe', 'winlogon.exe', 'system'
        ]
        try:
            return proc.info['name'].lower() in critical_processes
        except:
            return True
    
    def save_config(self):
        """Save configuration to JSON file"""
        config = {
            'whitelisted_apps': self.whitelisted_apps
        }
        with open(self.config_file, 'w') as f:
            json.dump(config, f, indent=2)
    
    def load_config(self):
        """Load configuration from JSON file"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                    self.whitelisted_apps = config.get('whitelisted_apps', [])
                
                # If we have a saved whitelist, unlock the mode tab
                if self.whitelisted_apps:
                    self.notebook.tab(1, state='normal')
            except Exception as e:
                print(f"Error loading config: {e}")


def main():
    root = tk.Tk()
    
    # Configure style
    style = ttk.Style()
    style.theme_use('clam')
    
    # Custom button style
    style.configure('Accent.TButton', 
                   background='#4CAF50',
                   foreground='white',
                   font=('Helvetica', 11, 'bold'))
    
    app = PerformaniteApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
