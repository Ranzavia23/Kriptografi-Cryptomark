import cv2
import numpy as np
import scipy.io.wavfile as wav
from kripto import generate_keys, encrypt, decrypt, ciphertext_to_binary, binary_to_ciphertext
from stegano import generate_bbs_noise, embed_watermark_image, extract_watermark_image, embed_watermark_audio, extract_watermark_audio
from utils import calculate_psnr

if __name__ == "__main__":
    print("=== START ENGINE: CRYPTOMARK MODULAR (IMAGE & AUDIO) ===")
    
    # 1. PERSIAPAN DATA & KUNCI (Berlaku untuk keduanya)
    pub_key, priv_key = generate_keys()
    stego_key = 12345
    
    print("\n" + "="*40)
    print(" 🖼️ FASE 1: PENGUJIAN GAMBAR (.PNG)")
    print("="*40)
    
    pesan_gambar = "Lisensi-Gambar-Kel2"
    c1_img, c2_img = encrypt(pub_key, pesan_gambar)
    biner_img = ciphertext_to_binary(c1_img, c2_img)
    derau_img = generate_bbs_noise(stego_key, len(biner_img))
    
    #EMBEDDING GAMBAR
    cover = cv2.imread("Player.png", cv2.IMREAD_UNCHANGED)
    channel_biru = cover[:, :, 0].copy()
    alpha_img = 1
    channel_biru = np.clip(channel_biru, alpha_img, 255 - alpha_img)
    
    stego_biru = embed_watermark_image(channel_biru, biner_img, derau_img, alpha_img)
    stego_img = cover.copy()
    stego_img[:, :, 0] = stego_biru
    cv2.imwrite("stego_modular.png", stego_img)
    
    psnr = calculate_psnr(channel_biru, stego_biru)
    print(f"[+] Gambar diproteksi! PSNR: {psnr:.2f} dB")
    
    # EXTRACTION GAMBAR
    curian_img = cv2.imread("stego_modular.png", cv2.IMREAD_UNCHANGED)
    biner_eks_img = extract_watermark_image(curian_img[:, :, 0], channel_biru, derau_img, len(biner_img), alpha_img)
    c1_e_img, c2_e_img = binary_to_ciphertext(biner_eks_img)
    teks_asli_img = decrypt(priv_key, pub_key, c1_e_img, c2_e_img)
    print(f"[+] Hasil Ekstraksi Gambar: {teks_asli_img}")


    print("\n" + "="*40)
    print(" 🎵 FASE 2: PENGUJIAN AUDIO (.WAV)")
    print("="*40)
    
    pesan_audio = "Lisensi-Audio-Kel2"
    c1_aud, c2_aud = encrypt(pub_key, pesan_audio)
    biner_aud = ciphertext_to_binary(c1_aud, c2_aud)
    derau_aud = generate_bbs_noise(stego_key, len(biner_aud))
    
    #EMBEDDING AUDIO
    try:
        sample_rate, audio_data = wav.read("typing.wav")
        is_stereo = len(audio_data.shape) > 1
        channel_target = audio_data[:, 0].copy() if is_stereo else audio_data.copy()
        
        alpha_aud = 10
        channel_stego_aud = embed_watermark_audio(channel_target, biner_aud, derau_aud, alpha_aud)
        
        audio_stego = audio_data.copy()
        if is_stereo:
            audio_stego[:, 0] = channel_stego_aud
        else:
            audio_stego = channel_stego_aud
            
        wav.write("stego_modular.wav", sample_rate, audio_stego)
        print("[+] Audio berhasil diproteksi dan disimpan sebagai 'stego_modular.wav'!")
        
        # EXTRACTION AUDIO
        sr_curian, aud_curian = wav.read("stego_modular.wav")
        channel_curian_aud = aud_curian[:, 0] if is_stereo else aud_curian
        
        biner_eks_aud = extract_watermark_audio(channel_curian_aud, channel_target, derau_aud, len(biner_aud), alpha_aud)
        c1_e_aud, c2_e_aud = binary_to_ciphertext(biner_eks_aud)
        teks_asli_aud = decrypt(priv_key, pub_key, c1_e_aud, c2_e_aud)
        print(f"[+] Hasil Ekstraksi Audio: {teks_asli_aud}")
        
    except FileNotFoundError:
        print("[-] File 'bgm.wav' tidak ditemukan, skip pengujian audio.")

    print("\nSEMUA ENGINE BERJALAN SEMPURNA")