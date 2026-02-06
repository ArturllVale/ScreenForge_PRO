import customtkinter as ctk


class MonitorSelectDialog(ctk.CTkToplevel):
    """Dialog to select monitor."""
    def __init__(self, monitors, callback):
        super().__init__()
        self.callback = callback
        self.monitors = monitors
        self.selected_monitor = 1
        
        self.title("Selecione o Monitor")
        self.geometry("300x150")
        self.resizable(False, False)
        self.configure(fg_color='#1a1a24')
        self.attributes('-topmost', True)
        
        ctk.CTkLabel(self, text="Qual monitor deseja gravar?", 
                    font=ctk.CTkFont(size=14, weight='bold')).pack(pady=(20, 10))
        
        monitor_names = [f"Monitor {i} ({m['width']}x{m['height']})" for i, m in enumerate(monitors[1:], 1)]
        self.menu = ctk.CTkOptionMenu(self, values=monitor_names, command=self._set_monitor)
        self.menu.set(monitor_names[0])
        self.menu.pack(pady=10)
        
        ctk.CTkButton(self, text="Confirmar", command=self._confirm, fg_color='#00d4ff', text_color='black').pack(pady=10)
        
    def _set_monitor(self, choice):
        self.selected_monitor = int(choice.split()[1])
        
    def _confirm(self):
        self.callback(self.selected_monitor)
        # Delay destruction to allow event processing to finish and avoid TclError
        self.after(100, self.destroy)
