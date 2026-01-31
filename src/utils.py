import numpy as np

def message_to_binary(message):
    """Converts a string message to its binary representation."""
    if isinstance(message, str):
        return ''.join([format(ord(i), "08b") for i in message])
    elif isinstance(message, bytes) or isinstance(message, np.ndarray):
        return [format(i, "08b") for i in message]
    elif isinstance(message, int) or isinstance(message, np.uint8):
        return format(message, "08b")
    else:
        raise TypeError("Input type not supported")

def binary_to_message(binary_data):
    """Converts a binary string to its string representation."""
    all_bytes = [binary_data[i: i+8] for i in range(0, len(binary_data), 8)]
    decoded_data = ""
    for byte in all_bytes:
        decoded_data += chr(int(byte, 2))
    return decoded_data

def str_to_bin(string):
    """Alternative helper for string to binary."""
    return ''.join(format(ord(x), '08b') for x in string)

def bin_to_str(binary):
    """Alternative helper for binary to string."""
    data = int(binary, 2)
    return data.to_bytes((data.bit_length() + 7) // 8, 'big').decode()
