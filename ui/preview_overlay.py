import customtkinter as ctk


class PreviewOverlay(ctk.CTkToplevel):
    """Recording border overlay with countdown."""
    
    def __init__(self, region, on_countdown_done):
        super().__init__()
        self.region = region
        self.on_countdown_done = on_countdown_done
        self.countdown = 3
        
        # Transparent borderless window
        self.overrideredirect(True)
        self.attributes('-topmost', True)
        self.attributes('-transparentcolor', 'black')
        self.configure(fg_color='black')
        
        self._position()
        
        self.canvas = ctk.CTkCanvas(self, bg='black', highlightthickness=0)
        self.canvas.pack(fill='both', expand=True)
        
        self._draw_border()
        self._start_countdown()
    
    def _position(self):
        if self.region:
            # Margin must be larger to draw border consistently outside capture zone
            self.margin = 30 
            self.geometry(f"{self.region['width']+self.margin*2}x{self.region['height']+self.margin*2}+"
                         f"{self.region['left']-self.margin}+{self.region['top']-self.margin}")
        else:
            self.margin = 0
            self.geometry(f"{self.winfo_screenwidth()}x{self.winfo_screenheight()}+0+0")
    
    def _draw_border(self, recording=False):
        self.canvas.delete('all')
        w, h = self.winfo_width() or 200, self.winfo_height() or 200
        m = self.margin
        
        # Border offset just inside the margin
        border_offset = 4
        x1, y1 = m - border_offset, m - border_offset
        x2, y2 = w - m + border_offset, h - m + border_offset
        
        color = '#ff4757' if recording else '#ffa502'
        self.canvas.create_rectangle(x1, y1, x2, y2, outline=color, width=3, dash=(10, 5))
        
        # Corner markers
        cs = 20
        # Markers
        for x, y, dx, dy in [(x1, y1, 1, 1), (x2, y1, -1, 1), (x1, y2, 1, -1), (x2, y2, -1, -1)]:
            self.canvas.create_line(x, y, x + cs*dx, y, fill='white', width=3)
            self.canvas.create_line(x, y, x, y + cs*dy, fill='white', width=3)
        
        if self.countdown > 0:
            cx, cy = w // 2, h // 2
            self.canvas.create_oval(cx-40, cy-40, cx+40, cy+40, fill='#1a1a2e', outline='')
            self.canvas.create_text(cx, cy, text=str(self.countdown),
                                   fill='#ffa502', font=('Segoe UI', 36, 'bold'))
        elif recording:
            # Rec dot positioned ABOVE the border (in the margin) so it's not recorded
            # y1 is the top of the border. We want to be above y1.
            py = y1 - 20
            px = x1
            
            self.canvas.create_oval(px, py, px+14, py+14, fill='#ff4757', outline='')
            self.canvas.create_text(px+20, py+7, text='REC', fill='white',
                                   font=('Segoe UI', 10, 'bold'), anchor='w')

    def _start_countdown(self):
        if self.countdown > 0:
            self._draw_border()
            self.countdown -= 1
            self.after(1000, self._start_countdown)
        else:
            self._draw_border(recording=True)
            self.on_countdown_done()
    
    def show_recording(self):
        self._draw_border(recording=True)
    
    def hide_overlay(self):
        self.after(100, self.destroy)
