import customtkinter as ctk
from tkinter import filedialog, messagebox
import tempfile
import time
import os
import threading
import mss
import logging
import json
import sounddevice as sd

from recorder import ScreenRecorder
from encoder import encode
from config import PRESETS, QUALITY
from storage import load_settings, save_settings

from .monitor_select import MonitorSelectDialog
from .region_selector import RegionDrawer, RegionAdjuster
from .preview_overlay import PreviewOverlay


class ScreenForgeApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("ScreenForge PRO")
        self.geometry("520x500") # Increased height for extra settings
        self.resizable(False, False)
        
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        self.recorder = ScreenRecorder()
        self.raw_file = None
        self.current_region = None
        self.start_time = None
        self.preview_overlay = None
        self.recording_timer = None
        
        self.current_monitor = 1
        self.target_resolution = None # For upscaling
        
        self.encoding_progress = 0.0
        self.is_encoding = False
        
        self._setup_logging()
        self._load_settings()
        
        self._build_ui()
        self._setup_hotkeys()
    
    def _setup_logging(self):
        logging.basicConfig(
            filename='screenforge.log', 
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
        logging.info("Application started")

    def _load_settings(self):
        try:
            self.settings = load_settings()
        except Exception as e:
            logging.error(f"Failed to load settings: {e}")
            self.settings = {}
        
        # Defaults
        self.hotkey_start = self.settings.get('hotkey_start', 'f9')
        self.hotkey_stop = self.settings.get('hotkey_stop', 'f10')

    def _save_settings(self):
        try:
            save_settings({
                'hotkey_start': self.hotkey_start,
                'hotkey_stop': self.hotkey_stop
            })
        except Exception as e:
            logging.error(f"Failed to save settings: {e}")
    
    def _build_ui(self):
        self.configure(fg_color='#0d0d12')
        
        # Main container
        main = ctk.CTkFrame(self, fg_color='transparent')
        main.pack(fill='both', expand=True, padx=30, pady=25)
        
        # === Header ===
        header = ctk.CTkFrame(main, fg_color='transparent')
        header.pack(fill='x', pady=(0, 20))
        
        title_frame = ctk.CTkFrame(header, fg_color='transparent')
        title_frame.pack(side='left')
        
        ctk.CTkLabel(
            title_frame, text="ScreenForge",
            font=ctk.CTkFont(family='Segoe UI', size=28, weight='bold'),
            text_color='white'
        ).pack(anchor='w')
        
        ctk.CTkLabel(
            title_frame, text="Professional Screen Recorder",
            font=ctk.CTkFont(size=12), text_color='#888'
        ).pack(anchor='w')
        
        # Status
        self.status_label = ctk.CTkLabel(
            header, text="⚪ Pronto",
            font=ctk.CTkFont(size=14, weight='bold'),
            fg_color='#1a1a24', corner_radius=10,
            width=120, height=40
        )
        self.status_label.pack(side='right')

        # Settings Button
        self.settings_btn = ctk.CTkButton(
            header, text="⚙", width=40, height=40,
            fg_color='#1a1a24', hover_color='#2a2a38',
            font=ctk.CTkFont(size=20),
            command=self._open_settings_dialog
        )
        self.settings_btn.pack(side='right', padx=(0, 10))
        
        # === Settings Card ===
        card = ctk.CTkFrame(main, fg_color='#1a1a24', corner_radius=16)
        card.pack(fill='x', pady=(0, 20))
        
        settings = ctk.CTkFrame(card, fg_color='transparent')
        settings.pack(fill='x', padx=24, pady=24)
        
        # Grid: 3 columns
        for i in range(3):
            settings.columnconfigure(i, weight=1, uniform='col')
        
        # FPS
        ctk.CTkLabel(settings, text="FPS", font=ctk.CTkFont(size=11, weight='bold'),
                     text_color='#00d4ff').grid(row=0, column=0, sticky='w', pady=(0, 8))
        self.fps_var = ctk.StringVar(value="60")
        self.fps_menu = ctk.CTkOptionMenu(
            settings, values=["30", "60", "120"],
            variable=self.fps_var, width=130,
            fg_color='#252530', button_color='#2a2a38',
            button_hover_color='#353545'
        )
        self.fps_menu.grid(row=1, column=0, sticky='ew', padx=(0, 8))
        
        # Area
        ctk.CTkLabel(settings, text="ÁREA", font=ctk.CTkFont(size=11, weight='bold'),
                     text_color='#00d4ff').grid(row=0, column=1, sticky='w', padx=8, pady=(0, 8))
        self.preset_var = ctk.StringVar(value="Tela Inteira")
        self.preset_menu = ctk.CTkOptionMenu(
            settings, values=list(PRESETS.keys()),
            variable=self.preset_var, width=140,
            fg_color='#252530', button_color='#2a2a38',
            button_hover_color='#353545'
        )
        self.preset_menu.grid(row=1, column=1, sticky='ew', padx=8)
        
        # Quality
        ctk.CTkLabel(settings, text="QUALIDADE", font=ctk.CTkFont(size=11, weight='bold'),
                     text_color='#00d4ff').grid(row=0, column=2, sticky='w', padx=(8, 0), pady=(0, 8))
        self.quality_var = ctk.StringVar(value="Alta")
        self.quality_menu = ctk.CTkOptionMenu(
            settings, values=list(QUALITY.keys()),
            variable=self.quality_var, width=130,
            fg_color='#252530', button_color='#2a2a38',
            button_hover_color='#353545'
        )
        self.quality_menu.grid(row=1, column=2, sticky='ew', padx=(8, 0))

        # Mic
        ctk.CTkLabel(settings, text="MICROFONE", font=ctk.CTkFont(size=11, weight='bold'),
                     text_color='#00d4ff').grid(row=2, column=0, sticky='w', pady=(16, 8))
        self.mic_var = ctk.BooleanVar(value=False)
        self.mic_switch = ctk.CTkSwitch(
            settings, text="Gravar Áudio", variable=self.mic_var, progress_color='#00d4ff',
            font=ctk.CTkFont(size=12)
        )
        self.mic_switch.grid(row=3, column=0, sticky='w', padx=(0, 8))

        # Audio Device Selection
        try:
            all_devices = sd.query_devices()
            self.input_devices = []
            for i, d in enumerate(all_devices):
                if d['max_input_channels'] > 0:
                     d['id'] = i
                     self.input_devices.append(d)
            
            self.device_names = [d['name'] for d in self.input_devices]
            # Add default option
            self.device_names.insert(0, "Padrão do Sistema")
        except Exception as e:
            logging.error(f"Error querying audio devices: {e}")
            self.device_names = ["Padrão do Sistema"]
            self.input_devices = []
        
        self.audio_device_var = ctk.StringVar(value="Padrão do Sistema")
        self.audio_device_menu = ctk.CTkOptionMenu(
            settings, values=self.device_names,
            variable=self.audio_device_var, width=140,
            fg_color='#252530', button_color='#2a2a38',
            button_hover_color='#353545'
        )
        self.audio_device_menu.grid(row=4, column=0, sticky='ew', padx=(0, 8), pady=(5,0))

        # Encoder
        ctk.CTkLabel(settings, text="ENCODER", font=ctk.CTkFont(size=11, weight='bold'),
                     text_color='#00d4ff').grid(row=2, column=1, sticky='w', padx=8, pady=(16, 8))
        self.encoder_var = ctk.StringVar(value="GPU (Hardware)")
        self.encoder_menu = ctk.CTkOptionMenu(
            settings, values=["CPU", "GPU (Hardware)"],
            variable=self.encoder_var, width=140,
            fg_color='#252530', button_color='#2a2a38',
            button_hover_color='#353545'
        )
        self.encoder_menu.grid(row=3, column=1, sticky='ew', padx=8)
        
        # === Buttons ===
        btn_frame = ctk.CTkFrame(main, fg_color='transparent')
        btn_frame.pack(fill='x', pady=(0, 10))
        
        self.start_btn = ctk.CTkButton(
            btn_frame, text="●  Iniciar Gravação",
            font=ctk.CTkFont(size=15, weight='bold'),
            fg_color='#00d4ff', hover_color='#00a8cc',
            text_color='black', height=50, corner_radius=12,
            command=self._on_start
        )
        self.start_btn.pack(side='left', expand=True, fill='x', padx=(0, 8))
        
        self.stop_btn = ctk.CTkButton(
            btn_frame, text="■  Parar",
            font=ctk.CTkFont(size=15, weight='bold'),
            fg_color='transparent', hover_color='#ff4757',
            border_color='#ff4757', border_width=2,
            text_color='#ff4757', height=50, corner_radius=12,
            width=120, command=self._on_stop, state='disabled'
        )
        self.stop_btn.pack(side='right')
        
        # Progress Bar (initially hidden)
        self.progress_bar = ctk.CTkProgressBar(main, height=15, corner_radius=8, progress_color='#00d4ff')
        self.progress_bar.set(0)
        
        # Hotkey hint
        ctk.CTkLabel(
            main, text="F9 iniciar  •  F10 parar",
            font=ctk.CTkFont(size=10), text_color='#555'
        ).pack()
    
    def _setup_hotkeys(self):
        try:
            import keyboard
            keyboard.unhook_all()
            keyboard.add_hotkey(self.hotkey_start, lambda: self.after(0, self._on_start))
            keyboard.add_hotkey(self.hotkey_stop, lambda: self.after(0, self._on_stop))
        except ImportError:
            pass
        except Exception as e:
            logging.error(f"Failed to setup hotkeys: {e}")

    def _open_settings_dialog(self):
        toplevel = ctk.CTkToplevel(self)
        toplevel.title("Configurações")
        toplevel.geometry("300x250")
        toplevel.resizable(False, False)
        toplevel.attributes("-topmost", True)
        
        ctk.CTkLabel(toplevel, text="Atalhos de Teclado", font=ctk.CTkFont(size=14, weight='bold')).pack(pady=10)
        
        frame = ctk.CTkFrame(toplevel, fg_color='transparent')
        frame.pack(fill='x', padx=20)
        
        ctk.CTkLabel(frame, text="Iniciar:").grid(row=0, column=0, sticky='w', pady=5)
        start_entry = ctk.CTkEntry(frame)
        start_entry.insert(0, self.hotkey_start)
        start_entry.grid(row=0, column=1, sticky='ew', padx=10)
        
        ctk.CTkLabel(frame, text="Parar:").grid(row=1, column=0, sticky='w', pady=5)
        stop_entry = ctk.CTkEntry(frame)
        stop_entry.insert(0, self.hotkey_stop)
        stop_entry.grid(row=1, column=1, sticky='ew', padx=10)
        
        def save():
            self.hotkey_start = start_entry.get()
            self.hotkey_stop = stop_entry.get()
            self._save_settings()
            self._setup_hotkeys()
            toplevel.destroy()
            
        ctk.CTkButton(toplevel, text="Salvar", command=save, fg_color='#00d4ff', text_color='black').pack(pady=20)
    
    def _on_start(self):
        if self.recorder.is_recording() or self.is_encoding:
            return
        
        preset_name = self.preset_var.get()
        preset = PRESETS[preset_name]
        
        # Reset target resolution
        self.target_resolution = None
        
        if preset == "manual":
            self.withdraw()
            RegionDrawer(self._on_region_selected)
        elif preset is None:
            # Full Screen
            with mss.mss() as sct:
                if len(sct.monitors) > 2: # monitors[0] is all, 1 is first, 2 is second...
                    MonitorSelectDialog(sct.monitors, self._on_monitor_selected)
                else:
                    self._on_monitor_selected(1)
        else:
            # Fixed ratio preset (Shorts, HD, FHD)
            w, h = preset
            self.target_resolution = (w, h)
            
            # Start "Adjuster" with ratio locked
            self.withdraw()
            ratio = w / h
            
            # Get current screen dims for initial placement check
            sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
            
            RegionAdjuster(w, h, (sw, sh), self._on_region_selected, aspect_ratio=ratio)

    def _on_monitor_selected(self, monitor_index):
         self.current_monitor = monitor_index
         self.current_region = None # Full screen
         self._show_preview_and_start()

    def _on_region_selected(self, region):
        self.deiconify()
        if region:
            self.current_region = region
            # If we are in a Preset mode (target_resolution set), we keep it set.
            # The region captured might be smaller/larger, but aspect is correct.
            self._show_preview_and_start()
        else:
            self.status_label.configure(text="⚪ Cancelado")
    
    def _show_preview_and_start(self):
        self.status_label.configure(text="⏳ Preparando...")
        self.start_btn.configure(state='disabled')
        self.preview_overlay = PreviewOverlay(self.current_region, self._start_recording)
    
    def _start_recording(self):
        self.raw_file = tempfile.mktemp(suffix=".avi")
        fps = int(self.fps_var.get())
        
        # Get audio device
        device_index = None
        device_name = self.audio_device_var.get()
        if device_name != "Padrão do Sistema":
            for d in self.input_devices:
                if d['name'] == device_name:
                    device_index = d['id']
                    break
        
        # Use current_monitor for full screen, or region if selected
        self.recorder.start(self.raw_file, fps, self.current_region, self.current_monitor, self.quality_var.get(), self.mic_var.get(), device_index)
        self.start_time = time.time()
        
        self.status_label.configure(text="🔴 00:00", text_color='#ff4757')
        self.stop_btn.configure(state='normal')
        
        if self.preview_overlay:
            self.preview_overlay.show_recording()
        
        self._update_timer()
    
    def _update_timer(self):
        if self.recorder.is_recording() and self.start_time:
            elapsed = time.time() - self.start_time
            mins, secs = int(elapsed // 60), int(elapsed % 60)
            self.status_label.configure(text=f"🔴 {mins:02d}:{secs:02d}")
            self.recording_timer = self.after(100, self._update_timer)
    
    def _on_stop(self):
        if not self.recorder.is_recording():
            return
        
        if self.recording_timer:
            self.after_cancel(self.recording_timer)
        
        self.recorded_frames = self.recorder.stop()
        recording_duration = time.time() - self.start_time
        
        if self.preview_overlay:
            self.preview_overlay.hide_overlay()
            self.preview_overlay = None
        
        if not self.raw_file or not os.path.exists(self.raw_file):
            self._reset()
            return
        
        out_path = filedialog.asksaveasfilename(
            title="Salvar vídeo",
            defaultextension=".mp4",
            filetypes=[("MP4", "*.mp4")]
        )
        
        if out_path:
            # Prepare UI for encoding
            self.status_label.configure(text="⚙ Convertendo...", text_color='#00d4ff')
            self.start_btn.configure(state='disabled')
            self.stop_btn.configure(state='disabled')
            self.progress_bar.pack(fill='x', padx=30, pady=(0, 20))
            
            # Start encoding thread
            self.is_encoding = True
            self.encoding_progress = 0.0
            
            threading.Thread(
                target=self._run_encoding,
                args=(self.raw_file, out_path, QUALITY[self.quality_var.get()], int(self.fps_var.get()), recording_duration, self.target_resolution, self.encoder_var.get(), self.recorder.audio_file, self.recorded_frames),
                daemon=True
            ).start()
            
            self._check_progress()
            
        else:
            if os.path.exists(self.raw_file):
                os.remove(self.raw_file)
            self._reset()

    def _run_encoding(self, raw, out, crf, fps, duration, target_res, encoder_type, audio_file, input_frames):
        def progress_callback(p):
            self.encoding_progress = p
            
        try:
            encode(raw, out, crf, fps, duration, target_res, progress_callback, encoder_type, audio_file, input_frames)
        except Exception as e:
            logging.error(f"Error encoding: {e}")
            # Use after to ensure messagebox runs in main thread context if needed, 
            # though tkinter allows some cross-thread calls, better safe
            self.after(0, lambda: messagebox.showerror("Erro na Exportação", f"Falha ao exportar vídeo:\n{e}"))
        finally:
            self.is_encoding = False

    def _check_progress(self):
        if self.is_encoding:
            self.progress_bar.set(self.encoding_progress)
            self.after(100, self._check_progress)
        else:
            self._encoding_finished()

    def _encoding_finished(self):
        self.progress_bar.pack_forget()
        self.status_label.configure(text="✅ Concluído!", text_color='#00d4ff')
        
        messagebox.showinfo("ScreenForge PRO", "✅ Vídeo exportado com sucesso!")
        
        self._reset()
    
    def _reset(self):
        self.raw_file = None
        self.start_time = None
        self.current_region = None
        self.is_encoding = False
        self.start_btn.configure(state='normal')
        self.stop_btn.configure(state='disabled')
        self.status_label.configure(text="⚪ Pronto", text_color='white')
    
    def destroy(self):
        if self.recorder.is_recording():
            self.recorder.stop()
        if self.preview_overlay:
            self.preview_overlay.hide_overlay()
        try:
            import keyboard
            keyboard.unhook_all()
        except:
            pass
        super().destroy()
