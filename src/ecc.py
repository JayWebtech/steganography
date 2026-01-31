import numpy as np

class Hamming74:
    def __init__(self):
        # Generator matrix G (4x7)
        self.G = np.array([
            [1, 1, 0, 1],
            [1, 0, 1, 1],
            [1, 0, 0, 0],
            [0, 1, 1, 1],
            [0, 1, 0, 0],
            [0, 0, 1, 0],
            [0, 0, 0, 1]
        ]).T # Transpose to make it 4x7 if used as G = [P | I] or standard form
        # Standard Hamming(7,4) Generator G = [P | I_4]
        # P = 
        # 1 1 0
        # 1 0 1
        # 0 1 1
        # 1 1 1
        # Let's use the standard definitions for clarity
        
        # Parity Check Matrix H (3x7)
        # Columns of H are non-zero 3-tuples
        self.H = np.array([
            [1, 0, 1, 0, 1, 0, 1],
            [0, 1, 1, 0, 0, 1, 1],
            [0, 0, 0, 1, 1, 1, 1]
        ])
        
        # Lookup table for syndrome error correction (syndrome -> error position)
        self.syndrome_map = {
            1: 0, # 001 -> Error in bit 0? No, checking H columns
            # Column 1 of H is [1,0,0]^T which is 1 in binary is wrong. 
            # Col 1 is [1,0,0] -> val 1. Col 2 is [0,1,0] -> val 2...
            # But indices are 0-based.
            # Let's just implement the syndrome calc directly.
            # If syndrome is column j of H, then error is in bit j.
            # H * r^T = s
        }

    def encode(self, data_bits):
        """Encodes 4 bits of data into 7 bits. Input: string or list/array of 4 bits."""
        d = np.array([int(b) for b in data_bits])
        if len(d) != 4:
            raise ValueError("Input length must be 4 bits")
            
        # Standard Hamming(7,4) encoding
        # p1 = d1 + d2 + d4
        # p2 = d1 + d3 + d4
        # p3 = d2 + d3 + d4
        
        # Data bits: d1, d2, d3, d4
        d1, d2, d3, d4 = d
        
        p1 = d1 ^ d2 ^ d4
        p2 = d1 ^ d3 ^ d4
        p3 = d2 ^ d3 ^ d4
        
        # Codeword: p1 p2 d1 p3 d2 d3 d4 (Standard ordering for easy syndrome check?)
        # Let's use simple systematic: d1 d2 d3 d4 p1 p2 p3
        # Recalculate P for [I | P] style if we want, but explicit equations are safer.
        
        # Using [p1, p2, d1, p3, d2, d3, d4] position mapping (1-based index):
        # 1: p1, 2: p2, 3: d1, 4: p3, 5: d2, 6: d3, 7: d4
        
        codeword = [p1, p2, d1, p3, d2, d3, d4]
        return ''.join(map(str, codeword))

    def decode(self, codeword_bits):
        """Decodes 7 bits back to 4 bits, correcting 1 error."""
        r = np.array([int(b) for b in codeword_bits])
        if len(r) != 7:
            raise ValueError("Input length must be 7 bits")
            
        # r = [p1, p2, d1, p3, d2, d3, d4]
        p1, p2, d1, p3, d2, d3, d4 = r
        
        # Calculate parity checks
        c1 = p1 ^ d1 ^ d2 ^ d4
        c2 = p2 ^ d1 ^ d3 ^ d4
        c3 = p3 ^ d2 ^ d3 ^ d4
        
        # Syndrome = c3 c2 c1 (binary value)
        syndrome = (c3 << 2) | (c2 << 1) | c1
        
        if syndrome != 0:
            # Error at position 'syndrome' (1-based index)
            # Flip the bit at index syndrome - 1
            r[syndrome - 1] ^= 1
            
        # Extract data bits: indices 2, 4, 5, 6 (0-based: [2, 4, 5, 6]) -> d1, d2, d3, d4
        corrected_d = [r[2], r[4], r[5], r[6]]
        return ''.join(map(str, corrected_d))

def encode_message_hamming(binary_message):
    """Encodes a full binary string using Hamming(7,4). Pads if necessary."""
    hm = Hamming74()
    encoded = ""
    # Pad to multiple of 4
    remainder = len(binary_message) % 4
    if remainder != 0:
        padding = 4 - remainder
        binary_message += '0' * padding
    
    for i in range(0, len(binary_message), 4):
        chunk = binary_message[i:i+4]
        encoded += hm.encode(chunk)
        
    return encoded

def decode_message_hamming(encoded_message):
    """Decodes a Hamming encoded string."""
    hm = Hamming74()
    decoded = ""
    for i in range(0, len(encoded_message), 7):
        chunk = encoded_message[i:i+7]
        if len(chunk) < 7: break # Ignore trailing incomplete bits
        decoded += hm.decode(chunk)
        
    return decoded
