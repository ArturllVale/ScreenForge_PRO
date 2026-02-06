import mss
import numpy as np
import cv2
import time
import threading
import sounddevice as sd
import soundfile as sf
import tempfile
import os
from config import QUALITY


class ScreenRecorder:
    def __init__(self):
        self._stop_event = threading.Event()
        self._thread = None
        self._audio_thread = None
        self.region = None
        self.audio_file = None

    def start(self, raw_path: str, fps: int, region: dict = None, monitor_index: int = 1, quality_mode: str = "Alta", record_audio: bool = False, audio_device_index: int = None):
        """Start recording to raw_path at given fps. Region is {left, top, width, height}."""
        self._stop_event.clear()
        self.region = region
        self.audio_file = None
        
        # Start Audio Recording if requested
        if record_audio:
            self.audio_file = tempfile.mktemp(suffix=".wav")
            self._audio_thread = threading.Thread(
                target=self._record_audio,
                args=(self.audio_file, audio_device_index),
                daemon=True
            )
            self._audio_thread.start()
        
        self._thread = threading.Thread(
            target=self._record,
            args=(raw_path, fps, region, monitor_index, quality_mode),
            daemon=True
        )
        self._thread.start()

    def stop(self):
        """Stop recording and wait for thread to finish."""
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        
        if self._audio_thread and self._audio_thread.is_alive():
            self._audio_thread.join(timeout=2.0)
            
        self._thread = None
        self._audio_thread = None

    def is_recording(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def _record_audio(self, filename, device_index=None):
        samplerate = 44100
        channels = 2
        
        try:
            with sf.SoundFile(filename, mode='x', samplerate=samplerate, channels=channels) as file:
                def callback(indata, frames, time, status):
                    if status:
                        print(status)
                    file.write(indata)
                
                with sd.InputStream(samplerate=samplerate, channels=channels, callback=callback, device=device_index):
                    while not self._stop_event.is_set():
                        time.sleep(0.1)
        except Exception as e:
            print(f"Audio recording error: {e}")

    def _record(self, raw_path: str, fps: int, region: dict, monitor_index: int, quality_mode: str):
        with mss.mss() as sct:
            # Use provided region or full monitor
            if region and all(k in region for k in ("left", "top", "width", "height")):
                monitor = region
            else:
                # Ensure monitor_index is valid, otherwise fallback to 1 (Primary)
                if monitor_index < 1 or monitor_index >= len(sct.monitors):
                    monitor_index = 1
                monitor = sct.monitors[monitor_index]

            w, h = monitor["width"], monitor["height"]

            # Use MJPG by default for performance
            # Use Uncompressed (0) for Ultra/Lossless to ensure 1:1 pixel quality
            # Check if the selected quality mode corresponds to 0 (Lossless)
            is_lossless = QUALITY.get(quality_mode, 10) == 0
            
            if is_lossless:
                fourcc = 0  # Uncompressed
            else:
                fourcc = cv2.VideoWriter_fourcc(*"MJPG")
                
            out = cv2.VideoWriter(raw_path, fourcc, fps, (w, h))

            if not out.isOpened():
                return

            frame_time = 1.0 / fps
            frame_count = 0
            
            while not self._stop_event.is_set():
                start_loop = time.perf_counter()
                
                try:
                    img = np.array(sct.grab(monitor))
                    frame = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
                    out.write(frame)
                    frame_count += 1
                except Exception as e:
                    print(f"Record error: {e}")
                
                # Cap FPS to avoid busy loop if grabbing is too fast (rare)
                elapsed = time.perf_counter() - start_loop
                if elapsed < frame_time:
                    time.sleep(frame_time - elapsed)

            out.release()
            self._final_frame_count = frame_count

    def stop(self):
        """Stop recording and wait for thread to finish. Returns number of frames captured."""
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        
        if self._audio_thread and self._audio_thread.is_alive():
            self._audio_thread.join(timeout=2.0)
            
        self._thread = None
        self._audio_thread = None
        return getattr(self, '_final_frame_count', 0)
