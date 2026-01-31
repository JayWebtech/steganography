import cv2
import numpy as np
from skimage.metrics import structural_similarity as ssim
from skimage.metrics import peak_signal_noise_ratio as psnr
import psutil
import time
import os

class Metrics:
    def __init__(self):
        pass

    @staticmethod
    def calculate_psnr(original_frame, stego_frame):
        """Calculates PSNR between two frames."""
        return psnr(original_frame, stego_frame)

    @staticmethod
    def calculate_ssim(original_frame, stego_frame):
        """Calculates SSIM between two frames."""
        # SSIM requires specifying the channel axis for multichannel images (multichannel=True is deprecated in newer versions, use channel_axis)
        # However, checking version or just handling 3D array is safer.
        # win_size needs to be smaller than the image side length.
        # Let's simple try-except or check dimensions
        try:
             s = ssim(original_frame, stego_frame, channel_axis=2)
        except TypeError: 
             # Fallback for older scikit-image versions
             s = ssim(original_frame, stego_frame, multichannel=True)
        return s

    @staticmethod
    def calculate_ber(original_msg, extracted_msg):
        """Calculates Bit Error Rate."""
        original_bin = ''.join(format(ord(i), '08b') for i in original_msg)
        extracted_bin = ''.join(format(ord(i), '08b') for i in extracted_msg)
        
        # Determine strictness: truncate to shorter length or pad?
        # Usually BER compares bits up to the length of the original
        min_len = min(len(original_bin), len(extracted_bin))
        errors = sum(c1 != c2 for c1, c2 in zip(original_bin[:min_len], extracted_bin[:min_len]))
        
        # Add error for length mismatch if necessary, but usually we just care about the content
        total_bits = max(len(original_bin), len(extracted_bin))
        if total_bits == 0: return 0.0
        
        # Treat missing/extra bits as errors? Let's stick to simple Hamming-like for now
        # If lengths differ significantly, BER is high.
        errors += abs(len(original_bin) - len(extracted_bin))
        
        return errors / total_bits

    @staticmethod
    def get_system_metrics():
        """Returns current CPU and Memory usage."""
        cpu_usage = psutil.cpu_percent(interval=0.1)
        memory_info = psutil.virtual_memory()
        memory_usage_mb = memory_info.used / (1024 * 1024)
        return cpu_usage, memory_usage_mb

    @staticmethod
    def calculate_video_metrics(original_video_path, stego_video_path):
        """Calculates average PSNR and SSIM for the whole video."""
        cap_orig = cv2.VideoCapture(original_video_path)
        cap_stego = cv2.VideoCapture(stego_video_path)
        
        psnr_vals = []
        ssim_vals = []
        
        while cap_orig.isOpened() and cap_stego.isOpened():
            ret1, frame1 = cap_orig.read()
            ret2, frame2 = cap_stego.read()
            
            if not ret1 or not ret2:
                break
                
            psnr_vals.append(Metrics.calculate_psnr(frame1, frame2))
            ssim_vals.append(Metrics.calculate_ssim(frame1, frame2))
            
        cap_orig.release()
        cap_stego.release()
        
        avg_psnr = np.mean(psnr_vals) if psnr_vals else 0
        avg_ssim = np.mean(ssim_vals) if ssim_vals else 0
        
        return avg_psnr, avg_ssim
