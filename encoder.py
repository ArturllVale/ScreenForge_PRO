import subprocess, os, re
import imageio_ffmpeg

def encode(input_avi, output_mp4, crf, fps, total_duration, target_resolution=None, callback=None, encoder_type="CPU", audio_file=None, input_frames=None):
    
    def _get_ffmpeg_cmd(current_codec):
        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
        cmd = [ffmpeg_exe, "-y"]
        
        # Calculate real input FPS to correct speed
        if input_frames and total_duration > 0:
            real_fps = input_frames / total_duration
            cmd.extend(["-r", str(real_fps)])
        
        # Inputs
        cmd.extend(["-i", input_avi])
        input_count = 1
        
        if audio_file and os.path.exists(audio_file):
            cmd.extend(["-i", audio_file])
            input_count += 1
        
        # Output Video settings - Force constant output framerate
        cmd.extend(["-r", str(fps)])
        
        # Codec specific settings
        cmd.extend(["-c:v", current_codec])
        
        if current_codec == "h264_nvenc":
            # NVIDIA GPU
            cmd.extend(["-preset", "p6"]) # p6 is better speed/quality balance than p7
            cmd.extend(["-tune", "hq"])
            if crf == 0:
                cmd.extend(["-rc", "constqp", "-qp", "0"])
            else:
                cmd.extend(["-rc", "vbr", "-cq", str(crf)])
            cmd.extend(["-pix_fmt", "yuv420p"])
            
        elif current_codec == "h264_amf":
            # AMD GPU
            cmd.extend(["-usage", "transcoding"])
            if crf == 0:
                cmd.extend(["-rc", "cqp", "-qp_i", "0", "-qp_p", "0"])
            else:
                # AMF uses different parameters, map CRF roughly
                # 0-51 scale mapping
                cmd.extend(["-rc", "cqp", "-qp_i", str(crf), "-qp_p", str(crf)])
            cmd.extend(["-pix_fmt", "yuv420p"])
            
        elif current_codec == "h264_qsv":
            # Intel QuickSync
            cmd.extend(["-preset", "medium"])
            if crf == 0:
                cmd.extend(["-global_quality", "0"])
            else:
                cmd.extend(["-global_quality", str(crf)])
            cmd.extend(["-pix_fmt", "nv12"]) # QSV prefers nv12
            
        else:
            # CPU (libx264)
            cmd.extend(["-preset", "faster"]) # Changed from veryslow to faster for Bandicam-like speed
            cmd.extend(["-crf", str(crf)])
            cmd.extend(["-pix_fmt", "yuv444p" if crf == 0 else "yuv420p"])
            cmd.extend(["-threads", "0"]) # Use all cores

        # Scaling
        if target_resolution:
            w, h = target_resolution
            cmd.extend(["-vf", f"scale={w}:{h}:flags=lanczos"])

        # Audio mapping and settings
        if input_count > 1:
            cmd.extend(["-map", "0:v", "-map", "1:a"])
            cmd.extend(["-c:a", "aac", "-b:a", "192k"]) # 192k is sufficient for most, faster than 320k
            cmd.extend(["-shortest"])

        cmd.append(output_mp4)
        return cmd

    def _run_encoding(cmd):
        # ffmpeg prints progress to stderr
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True,
            encoding='utf-8',
            errors='replace'
        )
        
        # Pattern to find time=00:00:05.12
        time_pattern = re.compile(r"time=(\d{2}):(\d{2}):(\d{2}\.\d+)")
        
        while True:
            line = process.stdout.readline()
            if not line and process.poll() is not None:
                break
                
            if line:
                # Parse progress
                match = time_pattern.search(line)
                if match and total_duration > 0:
                    h = int(match.group(1))
                    m = int(match.group(2))
                    s = float(match.group(3))
                    current_time = h * 3600 + m * 60 + s
                    
                    if callback:
                        progress = min(max(current_time / total_duration, 0.0), 1.0)
                        callback(progress)
        
        return process.returncode

    # Strategy: Try preferred encoders first
    encoders_to_try = []
    if "GPU" in encoder_type:
        # Try NVIDIA -> AMD -> Intel -> CPU
        encoders_to_try = ["h264_nvenc", "h264_amf", "h264_qsv", "libx264"]
    else:
        encoders_to_try = ["libx264"]
        
    last_error = None
    
    for codec in encoders_to_try:
        try:
            print(f"Attempting encoding with codec: {codec}")
            cmd = _get_ffmpeg_cmd(codec)
            ret_code = _run_encoding(cmd)
            
            if ret_code == 0:
                print(f"Success with {codec}")
                # Cleanup
                if os.path.exists(input_avi):
                    os.remove(input_avi)
                if audio_file and os.path.exists(audio_file):
                    os.remove(audio_file)
                return # Done!
            else:
                print(f"Codec {codec} failed with code {ret_code}. Trying next...")
                
        except Exception as e:
            print(f"Error running codec {codec}: {e}")
            last_error = e
            continue
            
    # If we get here, all failed
    raise Exception(f"All encoding attempts failed. Last error: {last_error}")
