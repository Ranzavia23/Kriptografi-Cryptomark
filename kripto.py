from Crypto.Util.number import getPrime, inverse, bytes_to_long, long_to_bytes
import random

def generate_keys(bits=256):
    p = getPrime(bits)
    g = random.randint(2, p - 1)
    x = random.randint(2, p - 2)
    y = pow(g, x, p)
    return (p, g, y), x

def encrypt(public_key, plaintext):
    p, g, y = public_key
    m = bytes_to_long(plaintext.encode('utf-8'))
    if m >= p:
        raise ValueError("Teks terlalu panjang!")
    k = random.randint(2, p - 2)
    c1 = pow(g, k, p)
    c2 = (m * pow(y, k, p)) % p
    return c1, c2

def decrypt(private_key, public_key, c1, c2):
    p, g, y = public_key
    x = private_key
    c1_x = pow(c1, x, p)
    c1_x_inv = inverse(c1_x, p)
    m = (c2 * c1_x_inv) % p
    return long_to_bytes(m).decode('utf-8')

def ciphertext_to_binary(c1, c2):
    bin_c1 = bin(c1)[2:].zfill(256)
    bin_c2 = bin(c2)[2:].zfill(256)
    return bin_c1 + bin_c2

def binary_to_ciphertext(biner_pesan):
    bin_c1 = biner_pesan[:256]
    bin_c2 = biner_pesan[256:]
    return int(bin_c1, 2), int(bin_c2, 2)