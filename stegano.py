import numpy as np

def generate_bbs_noise(stego_key_seed, length):
    p_bbs = 30000000091 
    q_bbs = 40000000003
    n = p_bbs * q_bbs
    x = (stego_key_seed * stego_key_seed) % n
    noise_sequence = []
    for _ in range(length):
        x = (x * x) % n
        noise_sequence.append(str(x % 2)) 
    return "".join(noise_sequence)

def embed_watermark_image(image_channel, biner_pesan, derau_semu, alpha=1):
    flat_image = image_channel.flatten()
    stego_image = flat_image.copy()
    pesan_polar = [1 if bit == '1' else -1 for bit in biner_pesan]
    noise_polar = [1 if bit == '1' else -1 for bit in derau_semu]

    for i in range(len(pesan_polar)):
        W = pesan_polar[i] * noise_polar[i] 
        stego_image[i] = int(flat_image[i]) + (alpha * W)
        
    return stego_image.reshape(image_channel.shape)

def extract_watermark_image(stego_channel, original_channel, derau_semu, panjang_pesan, alpha=1):
    flat_stego = stego_channel.flatten()
    flat_ori = original_channel.flatten()
    noise_polar = [1 if bit == '1' else -1 for bit in derau_semu]
    
    ekstrak_biner = ""
    for i in range(panjang_pesan):
        W_ekstrak = (int(flat_stego[i]) - int(flat_ori[i])) / alpha
        pesan_polar_ekstrak = W_ekstrak * noise_polar[i]
        ekstrak_biner += '1' if pesan_polar_ekstrak > 0 else '0'
            
    return ekstrak_biner

def embed_watermark_audio(audio_channel, biner_pesan, derau_semu, alpha=10):
    audio_float = audio_channel.astype(np.float32)
    pesan_polar = [1 if bit == '1' else -1 for bit in biner_pesan]
    noise_polar = [1 if bit == '1' else -1 for bit in derau_semu]
    stego_audio = audio_float.copy()
    
    for i in range(len(pesan_polar)):
        W = pesan_polar[i] * noise_polar[i]
        stego_audio[i] = audio_float[i] + (alpha * W)

    stego_audio = np.clip(stego_audio, -32768, 32767)
    return stego_audio.astype(np.int16)

def extract_watermark_audio(stego_channel, ori_channel, derau_semu, panjang_pesan, alpha=10):
    stego_float = stego_channel.astype(np.float32)
    ori_float = ori_channel.astype(np.float32)
    noise_polar = [1 if bit == '1' else -1 for bit in derau_semu]

    ekstrak_biner = ""
    for i in range(panjang_pesan):
        W_ekstrak = (stego_float[i] - ori_float[i]) / alpha
        pesan_polar_ekstrak = W_ekstrak * noise_polar[i]
        ekstrak_biner += '1' if pesan_polar_ekstrak > 0 else '0'
            
    return ekstrak_biner