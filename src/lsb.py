import cv2
import numpy as np
import os
from src.utils import message_to_binary, binary_to_message

class LSBSteganography:
    def __init__(self):
        self.delimiter = "#####"

    def encode_video(self, video_path, output_path, message, embedding_map_generator=None):
        """
        Embeds a secret message into a video file using LSB steganography.
        embedding_map_generator: Function that takes a frame and returns a boolean mask (1=Safe, 0=Unsafe).
        """
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError("Could not open video file.")

        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        
        # Use FFV1 (lossless) for .avi, or mp4v for .mp4 (but mp4v is lossy, so LSB fails)
        # To guarantee work, we default to FFV1 and recommend .avi output
        if output_path.endswith(".mp4"):
            # Try mp4v but it will likely fail LSB. 
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            print("Warning: MP4 format is lossy. LSB data might be corrupted. Use .avi with FFV1.")
        else:
            fourcc = cv2.VideoWriter_fourcc(*'FFV1')
            
        out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

        message = message + self.delimiter
        binary_message = message_to_binary(message)
        data_index = 0
        data_len = len(binary_message)

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            if data_index < data_len:
                if embedding_map_generator:
                    embedding_map = embedding_map_generator(frame)
                else:
                    embedding_map = None # None implies embed everywhere
                    
                frame, data_index = self.embed_data_into_frame(frame, binary_message, data_index, embedding_map)
            
            out.write(frame)

        cap.release()
        out.release()
        
        if data_index < data_len:
            print("Warning: Message truncated. Video too short.")

    def embed_data_into_frame(self, frame, binary_message, data_index, embedding_map=None):
        data_len = len(binary_message)
        if data_index >= data_len:
            return frame, data_index
            
        height, width, channels = frame.shape
        
        # Flattening loop update
        for row in range(height):
            for col in range(width):
                # Skip if map says don't embed
                if embedding_map is not None and embedding_map[row, col] == 0:
                    continue
                    
                pixel = frame[row, col]
                for c in range(channels):
                    if data_index < data_len:
                        pixel[c] = int(binary_message[data_index]) | (pixel[c] & 0xFE) 
                        data_index += 1
                    else:
                        break
                frame[row, col] = pixel
                if data_index >= data_len:
                    break
            if data_index >= data_len:
                break
                
        return frame, data_index

    def decode_video(self, video_path):
        """
        Extracts a secret message from a video file using optimized Numpy operations.
        """
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError("Could not open video file.")

        binary_delimiter = message_to_binary(self.delimiter)
        delimiter_len = len(binary_delimiter)
        
        # We process chunks of bits. 
        # To verify the delimiter, we only need to look at the tail of our collected data.
        collected_bits = []
        decoded_string = ""
        found = False
        
        # Optimization: We don't need to rebuild the huge string every time.
        # We can keep a buffer for the "potential delimiter" logic.
        
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            
            # Vectorized extraction
            # frame is (H, W, 3). Flatten to (N, 3) or just (N, )
            # We want the LSB of every channel.
            flat_frame = frame.reshape(-1)
            # Extract LSBs: bitwise AND with 1
            frame_bits_array = flat_frame & 1
            # Convert to string (efficient join) or keep as list until needed
            # Joining 1 million ints to string is still slow-ish but faster than loops.
            # Faster approach: assume 8 bits per char and pack them?
            # For exact LSB string matching:
            frame_bits = "".join(frame_bits_array.astype(str))
            
            collected_bits.append(frame_bits)
            
            # Check for delimiter in the last chunk + overlap
            # We only strictly need to check the tail spanning the delimiter length
            # Construct a sufficient tail from collected_bits
            
            # Since frame_bits is huge, let's just keep track of the *end* of the stream
            # But wait, the delimiter could be ANYWHERE in the frame.
            # So we check this frame's bits.
            # Issue: The delimiter might span across two frames.
            # So we grab the last (delimiter_len - 1) bits from previous frame + current frame bits
            
            # Simplified Logic:
            # maintain a 'tail' buffer
            full_current_block = "".join(collected_bits[-2:]) # Last 2 frames is enough? 
            # Actually, simply accumulating a MASSIVE string 'binary_data' is the memory killer.
            # We should try to find the delimiter index.
            
            # However, `binary_to_message` expects 8-bit chunks. 
            # If the delimiter is aligned to 8 bits, we can check char by char.
            # If not aligned, it's harder.
            # Our `message_to_binary` produces 8-bit aligned sequences.
            # So we can assume byte alignment? 
            # Yes, if we embedded sequentially.
            
            # Strategy:
            # 1. Append frame bits to a large buffer (or list of strings).
            # 2. Every N frames (or every frame), check if delimiter is present.
            # 3. Optimization: Just check the text conversion of the NEW data?
            
            # Super Optimized: 
            # Just search for the binary pattern of the delimiter in the bit stream!
            # Delimiter: "#####" -> binary string
            
            # We search in 'frame_bits'. BUT it might be split across frames.
            # So we prepend the last few bits of previous frame.
            
            # Let's use a simpler approach for stability + speed:
            # Accumulate bits. Search binary string.
            
            # Optimization: 
            # Don't accumulate ALL bits in memory if video is large.
            # But we need them to decode the message at the start.
            # So we DO need the beginning.
            
            # Let's append to a list `collected_bits`.
            # Check if `binary_delimiter` is in the newly added segment (plus overlap).
            
            # Note: `frame_bits` is a string of '0's and '1's.
            
             # Get overlap from previous
            search_window = frame_bits
            if len(collected_bits) > 1:
                 # Add just enough tail from previous to cover a split delimiter
                 prev_tail = collected_bits[-2][-(delimiter_len):]
                 search_window = prev_tail + frame_bits
            
            if binary_delimiter in search_window:
                found = True
                break
                
        cap.release()
        
        # Now reconstruct full string ONLY up to the delimiter
        if found:
            # Join all, find delimiter, slice
            all_bits = "".join(collected_bits)
            # Find the *first* occurrence
            end_idx = all_bits.find(binary_delimiter)
            message_bits = all_bits[:end_idx]
            decoded_string = binary_to_message(message_bits)
        else:
            # Attempt to decode whatever we have
            all_bits = "".join(collected_bits)
            try:
                decoded_string = binary_to_message(all_bits)
                if self.delimiter in decoded_string:
                     decoded_string = decoded_string.split(self.delimiter)[0]
            except:
                decoded_string = "" # Failed
                
        return decoded_string

    def extract_from_frame(self, frame, current_bit_count):
        # Deprecated by vectorized decode_video, but kept for compatibility if needed.
        # Vectorized implementation for single frame
        flat = frame.reshape(-1)
        bits = (flat & 1).astype(str) # This might be slow for huge arrays to convert to str individually
        # Faster: pack bits? 
        return "".join(bits), False
