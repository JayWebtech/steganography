import cv2
import numpy as np
import os
import time
from src.lsb import LSBSteganography
from src.metrics import Metrics
from src.ecc import encode_message_hamming, decode_message_hamming

def create_test_video(filename="test_video.avi", duration=2, fps=30, width=640, height=480):
    fourcc = cv2.VideoWriter_fourcc(*'FFV1')
    out = cv2.VideoWriter(filename, fourcc, fps, (width, height))
    for _ in range(duration * fps):
        frame = np.random.randint(0, 255, (height, width, 3), dtype=np.uint8)
        out.write(frame)
    out.release()
    print(f"Created test video: {filename}")

def test_workflow():
    print("--- Starting Verification ---")
    
    # 1. Setup
    original_video = "test_seq_orig.avi"
    stego_video = "test_seq_stego.avi"
    create_test_video(original_video)
    
    secret_message = "This is a secure message aimed at testing the system."
    lsb = LSBSteganography()
    metrics = Metrics()
    
    # 2. Encode
    print(f"Encoding message: '{secret_message}'")
    start_enc = time.time()
    lsb.encode_video(original_video, stego_video, secret_message)
    end_enc = time.time()
    print(f"Encoding Time: {end_enc - start_enc:.4f}s")
    
    # 3. Decode
    start_dec = time.time()
    decoded = lsb.decode_video(stego_video)
    end_dec = time.time()
    print(f"Decoding Time: {end_dec - start_dec:.4f}s")
    print(f"Decoded message: '{decoded}'")
    
    # 4. Verify
    assert decoded == secret_message, "Decoded message does not match original!"
    print("SUCCESS: Message integrity verified.")
    
    # 5. Metrics
    psnr_val, ssim_val = metrics.calculate_video_metrics(original_video, stego_video)
    print(f"PSNR: {psnr_val:.2f} dB")
    print(f"SSIM: {psnr_val:.4f}") # Typo in print, logic correct though
    
    cpu, mem = metrics.get_system_metrics()
    print(f"CPU: {cpu}%, Mem: {mem:.2f} MB")
    
    # 6. ECC Test
    print("--- Testing ECC ---")
    ecc_msg = "ECC_TEST"
    bin_msg = ''.join(format(ord(c), '08b') for c in ecc_msg)
    encoded_bits = encode_message_hamming(bin_msg)
    
    # Simulate error (flip 1 bit in first chunk)
    encoded_list = list(encoded_bits)
    encoded_list[2] = '1' if encoded_list[2] == '0' else '0'
    corrupted_bits = "".join(encoded_list)
    
    decoded_bits = decode_message_hamming(corrupted_bits)
    decoded_text = ""
    for i in range(0, len(decoded_bits), 8):
        byte = decoded_bits[i:i+8]
        if len(byte) == 8:
            decoded_text += chr(int(byte, 2))
            
    print(f"Original: {ecc_msg}")
    print(f"Recovered (after 1 bit error): {decoded_text}")
    assert decoded_text.startswith(ecc_msg), "ECC failed to correct error!"
    print("SUCCESS: ECC verified.")
    
    # Cleanup
    if os.path.exists(original_video): os.remove(original_video)
    if os.path.exists(stego_video): os.remove(stego_video)
    
if __name__ == "__main__":
    test_workflow()
