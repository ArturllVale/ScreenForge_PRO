import customtkinter as ctk
from storage import save_last_region, get_last_region


class RegionDrawer(ctk.CTkToplevel):
    """Fullscreen overlay for mouse-based region selection."""
    
    def __init__(self, callback):
        super().__init__()
        self.callback = callback
        self.start_x = None
        self.start_y = None
        self.rect_id = None
        self.dim_id = None
        
        # Fullscreen transparent
        self.attributes('-fullscreen', True)
        self.attributes('-alpha', 0.3)
        self.attributes('-topmost', True)
        self.configure(fg_color='black')
        self.config(cursor='cross')
        
        # Canvas for drawing
        self.canvas = ctk.CTkCanvas(self, bg='black', highlightthickness=0)
        self.canvas.pack(fill='both', expand=True)
        
        self.canvas.bind('<Button-1>', self.on_press)
        self.canvas.bind('<B1-Motion>', self.on_drag)
        self.canvas.bind('<ButtonRelease-1>', self.on_release)
        self.bind('<Escape>', lambda e: self.cancel())
    
    def on_press(self, event):
        self.start_x = event.x_root
        self.start_y = event.y_root
    
    def on_drag(self, event):
        if self.rect_id:
            self.canvas.delete(self.rect_id)
        if self.dim_id:
            self.canvas.delete(self.dim_id)
        
        x1, y1 = self.start_x, self.start_y
        x2, y2 = event.x_root, event.y_root
        
        self.rect_id = self.canvas.create_rectangle(
            x1, y1, x2, y2,
            outline='#00d4ff', width=2
        )
        
        w, h = abs(x2 - x1), abs(y2 - y1)
        self.dim_id = self.canvas.create_text(
            (x1 + x2) / 2, y1 - 20,
            text=f'{w} × {h}',
            fill='#00d4ff', font=('Segoe UI', 12, 'bold')
        )
    
    def on_release(self, event):
        x1, y1 = self.start_x, self.start_y
        x2, y2 = event.x_root, event.y_root
        
        left, top = min(x1, x2), min(y1, y2)
        width, height = abs(x2 - x1), abs(y2 - y1)
        
        self.after(100, self.destroy)
        
        if width > 10 and height > 10:
            self.callback({
                'left': left, 'top': top,
                'width': width, 'height': height
            })
        else:
            self.callback(None)
    
    def cancel(self):
        self.after(100, self.destroy)
        self.callback(None)


class RegionAdjuster(ctk.CTkToplevel):
    """Resizable window to adjust capture area for presets."""
    def __init__(self, initial_w, initial_h, monitor_dim, callback, aspect_ratio=None):
        super().__init__()
        self.callback = callback
        self.aspect_ratio = aspect_ratio
        self.header_height = 20
        
        # Initial geometry: Center on screen
        sw, sh = monitor_dim
        
        # Try to load last region
        last_region = get_last_region()
        
        if last_region:
            w = last_region['w']
            h_content = last_region['h']
            x = last_region['x']
            y = last_region['y']
        else:
            w = initial_w
            h_content = initial_h
            x = (sw - w) // 2
            y = (sh - (h_content + self.header_height)) // 2
        
        # Enforce aspect ratio and fit to screen
        if aspect_ratio:
            # 1. Enforce ratio on content first
            # We prioritize Width to drive Height
            h_content = int(w / aspect_ratio)
            
            # 2. Fit to screen (Safe Area: 95%)
            safe_w = int(sw * 0.95)
            safe_h = int(sh * 0.95) - self.header_height
            
            scale = 1.0
            if w > safe_w:
                scale = min(scale, safe_w / w)
            if h_content > safe_h:
                scale = min(scale, safe_h / h_content)
                
            if scale < 1.0:
                w = int(w * scale)
                h_content = int(h_content * scale)
        else:
            # Manual mode: just clamp
            w = min(w, sw - 50)
            h_content = min(h_content, sh - 100)
            
        # Final Window Height
        h = h_content + self.header_height

        # Final check if offscreen
        if x + w > sw: x = sw - w
        if y + h > sh: y = sh - h
        if x < 0: x = 0
        if y < 0: y = 0
        
        # Total window size includes header
        # Fixed layout to use pack() standard
        self.geometry(f"{w}x{h}+{x}+{y}")
        self.overrideredirect(True)
        self.attributes('-topmost', True)
        self.attributes('-transparentcolor', '#000001') # Nearly black
        self.configure(fg_color='#000001') # ENTIRE WINDOW BASE IS TRANSPARENT KEY
        
        # --- Header (Draggable) ---
        self.header = ctk.CTkFrame(self, fg_color='#1a1a24', corner_radius=0, height=self.header_height)
        self.header.pack(side='top', fill='x', pady=(0, 0))
        
        title = ctk.CTkLabel(self.header, text="Arraste Aqui", font=('Segoe UI', 7), text_color='#555')
        title.place(relx=0.5, rely=0.5, anchor='center')
        
        # Bind drag to header
        self.header.bind('<Button-1>', self._start_move)
        self.header.bind('<B1-Motion>', self._on_move)
        title.bind('<Button-1>', self._start_move)
        title.bind('<B1-Motion>', self._on_move)
        
        # --- Content / Capture Area ---
        # This part is transparent
        self.content_frame = ctk.CTkFrame(self, fg_color='#000001', corner_radius=0, border_width=2, border_color='#00d4ff')
        self.content_frame.pack(fill='both', expand=True)
        
        # --- Resize Handles ---
        self.sizegrip_size = 15
        self.grip = ctk.CTkFrame(self.content_frame, width=self.sizegrip_size, height=self.sizegrip_size, 
                                fg_color='#00d4ff', corner_radius=2)
        self.grip.place(relx=1.0, rely=1.0, anchor='se')
        self.grip.bind('<Button-1>', self._start_resize)
        self.grip.bind('<B1-Motion>', self._on_resize)
        self.grip.configure(cursor="size_nw_se")
        
        # Size Label
        self.size_label = ctk.CTkLabel(self.content_frame, text=f"{w}x{h}", text_color='#00d4ff', font=('Segoe UI', 12, 'bold'))
        self.size_label.place(relx=0.5, rely=0.5, anchor='center')
        
        # --- Buttons ---
        self.btn_frame = ctk.CTkFrame(self.content_frame, fg_color='transparent', height=40)
        self.btn_frame.place(relx=0.5, rely=1.0, anchor='s', y=-5)
        
        ctk.CTkButton(self.btn_frame, text="✔ Gravar", width=80, height=28,
                     fg_color='#00d4ff', text_color='black', command=self._confirm).pack(side='left', padx=5)
        ctk.CTkButton(self.btn_frame, text="✖ Cancelar", width=80, height=28,
                     fg_color='#ff4757', hover_color='#ff6b81', command=self._cancel).pack(side='left', padx=5)

        self.start_pos = None
        self.start_geo = None

    def _start_move(self, event):
        self.start_pos = (event.x_root, event.y_root)
        self.start_geo = (self.winfo_x(), self.winfo_y())

    def _on_move(self, event):
        dx = event.x_root - self.start_pos[0]
        dy = event.y_root - self.start_pos[1]
        self.geometry(f"+{self.start_geo[0] + dx}+{self.start_geo[1] + dy}")

    def _start_resize(self, event):
        self.start_pos = (event.x_root, event.y_root)
        self.start_geo = (self.winfo_width(), self.winfo_height())

    def _on_resize(self, event):
        dx = event.x_root - self.start_pos[0]
        dy = event.y_root - self.start_pos[1]
        
        w, h = self.start_geo
        
        # Apply aspect ratio to CONTENT area
        if self.aspect_ratio:
            # Calculate projection of mouse movement onto the aspect ratio vector
            # to allow smooth resizing from any direction
            r = self.aspect_ratio
            
            # Target dimensions based on mouse movement
            target_w = w + dx
            target_h_content = (h + dy) - self.header_height
            
            # Projection formula: find point on line w = r*h closest to (target_w, target_h_content)
            # new_h_c = (r * target_w + target_h_content) / (r**2 + 1)
            new_h_content = (r * target_w + target_h_content) / (r**2 + 1)
            
            new_w = int(new_h_content * r)
            new_h = int(new_h_content) + self.header_height
        else:
            new_w = w + dx
            new_h = h + dy
            
        if new_w < 150: new_w = 150
        if new_h < 150 + self.header_height: new_h = 150 + self.header_height
            
        self.geometry(f"{new_w}x{new_h}")
        self.size_label.configure(text=f"{new_w}x{new_h - self.header_height}")

    def _confirm(self):
        # Return region EXCLUDING header
        region = {
            'left': self.winfo_x(),
            'top': self.winfo_y() + self.header_height,
            'width': self.winfo_width(),
            'height': self.winfo_height() - self.header_height
        }
        self.callback(region)
        
        # Save this as the last used region
        # We save the WINDOW geometry (including header) to easily restore next time
        # The storage expects: x, y, w, h
        save_last_region(
            self.winfo_x(),
            self.winfo_y(),
            self.winfo_width(),
            self.winfo_height() - self.header_height # Save content height, logic in init adds header back
        )
        self.after(100, self.destroy)

    def _cancel(self):
        self.callback(None)
        self.after(100, self.destroy)
