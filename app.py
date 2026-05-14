import streamlit as st
import cv2
import numpy as np
import io
import scipy.io.wavfile as wav
import json
import os

from kripto import generate_keys, encrypt, decrypt, ciphertext_to_binary, binary_to_ciphertext
from stegano import generate_bbs_noise, embed_watermark_image, extract_watermark_image, embed_watermark_audio, extract_watermark_audio
from utils import calculate_psnr

st.set_page_config(page_title="CryptoMark System", page_icon="🛡️", layout="wide")
st.title("🛡️ CryptoMark: Game Asset Protection")
st.markdown("Sistem steganografi *Spread Spectrum* & kriptografi asimetris *ElGamal*.")

KEY_FILE = "cryptomark_keys.json"

def init_keys():
    if os.path.exists(KEY_FILE):
        with open(KEY_FILE, "r") as f:
            data = json.load(f)
            pub = (data['pub_key'][0], data['pub_key'][1], data['pub_key'][2])
            priv = data['priv_key']
            return pub, priv
    else:
        pub, priv = generate_keys()
        with open(KEY_FILE, "w") as f:
            json.dump({"pub_key": pub, "priv_key": priv}, f)
        return pub, priv

if 'pub_key' not in st.session_state:
    st.session_state.pub_key, st.session_state.priv_key = init_keys()

st.sidebar.header("🔑 Manajemen Kunci ElGamal")
st.sidebar.success("Kunci Publik & Privat Aktif dan Tersimpan Aman!")
st.sidebar.info("Dalam implementasi nyata, Kunci Privat (file .json ini) disimpan offline oleh Kreator.")

if st.sidebar.button("🔄 Buat Kunci Baru (Reset)", type="secondary"):
    if os.path.exists(KEY_FILE):
        os.remove(KEY_FILE)
    st.session_state.pub_key, st.session_state.priv_key = init_keys()
    st.sidebar.success("Kunci baru berhasil dibuat! Halaman akan direfresh...")
    st.rerun()

tab1, tab2 = st.tabs(["🔒 Fase Proteksi (Embed)", "🔓 Fase Verifikasi (Extract)"])

with tab1:
    st.header("Sisipkan Lisensi ke Aset")
    tipe_media = st.radio("Pilih Tipe Aset:", ["🖼️ Gambar (PNG)", "🎵 Audio BGM (WAV)"], horizontal=True)
    
    col1, col2 = st.columns(2)
    with col1:
        pesan_lisensi = st.text_input("Teks ID Lisensi", value="Lisensi-12345-ABCDE", max_chars=100)
        stego_key = st.number_input("Stego-Key (PIN Rahasia)", value=123456, step=1)

    if tipe_media == "🖼️ Gambar (PNG)":
        with col1:
            uploaded_file = st.file_uploader("Unggah Aset Sprite (PNG)", type=["png"])
            
        if uploaded_file is not None:
            file_bytes = np.asarray(bytearray(uploaded_file.read()), dtype=np.uint8)
            cover_img = cv2.imdecode(file_bytes, cv2.IMREAD_UNCHANGED)
            
            with col2:
                if len(cover_img.shape) == 3 and cover_img.shape[2] == 4:
                    tampil_img = cv2.cvtColor(cover_img, cv2.COLOR_BGRA2RGBA)
                else:
                    tampil_img = cv2.cvtColor(cover_img, cv2.COLOR_BGR2RGB)
                st.image(tampil_img, caption="Aset Original", use_container_width=True)

            if st.button("🚀 Eksekusi Proteksi Gambar!", type="primary"):
                with st.spinner('Mengenrkripsi dan Menyisipkan...'):
                    c1, c2 = encrypt(st.session_state.pub_key, pesan_lisensi)
                    biner_pesan = ciphertext_to_binary(c1, c2)
                    derau = generate_bbs_noise(stego_key, len(biner_pesan))
                    
                    channel_biru = cover_img[:, :, 0].copy()
                    alpha = 1
                    channel_biru = np.clip(channel_biru, alpha, 255 - alpha)
                    
                    stego_biru = embed_watermark_image(channel_biru, biner_pesan, derau, alpha)
                    stego_img = cover_img.copy()
                    stego_img[:, :, 0] = stego_biru
                    
                    psnr_val = calculate_psnr(channel_biru, stego_biru)
                    
                    is_success, buffer = cv2.imencode(".png", stego_img)
                    stego_bytes = io.BytesIO(buffer)
                    
                    st.success(f"Berhasil! Nilai PSNR: **{psnr_val:.2f} dB**")
                    
                    col_res1, col_res2 = st.columns(2)
                    with col_res1:
                        st.image(stego_bytes, caption="Aset Terproteksi", use_container_width=True)
                    with col_res2:
                        st.download_button("⬇️ Download Gambar Terproteksi", data=stego_bytes, file_name="CryptoMark_Stego.png", mime="image/png")

    else:
        with col1:
            uploaded_audio = st.file_uploader("Unggah Aset BGM (WAV)", type=["wav"])
            alpha_audio = st.slider("Nilai Alpha (Intensitas Noise)", min_value=1, max_value=50, value=10)
            
        if uploaded_audio is not None:
            sample_rate, audio_data = wav.read(uploaded_audio)
            
            with col2:
                st.audio(uploaded_audio, format="audio/wav")
                st.caption(f"Audio Original (Sample Rate: {sample_rate} Hz)")

            if st.button("🚀 Eksekusi Proteksi Audio!", type="primary"):
                with st.spinner('Mengenrkripsi dan Menyisipkan...'):
                    c1, c2 = encrypt(st.session_state.pub_key, pesan_lisensi)
                    biner_pesan = ciphertext_to_binary(c1, c2)
                    derau = generate_bbs_noise(stego_key, len(biner_pesan))
                    
                    is_stereo = len(audio_data.shape) > 1
                    channel_target = audio_data[:, 0].copy() if is_stereo else audio_data.copy()
                    
                    channel_stego = embed_watermark_audio(channel_target, biner_pesan, derau, alpha=alpha_audio)
                    
                    audio_stego = audio_data.copy()
                    if is_stereo:
                        audio_stego[:, 0] = channel_stego
                    else:
                        audio_stego = channel_stego
                        
                    audio_buffer = io.BytesIO()
                    wav.write(audio_buffer, sample_rate, audio_stego)
                    audio_bytes = audio_buffer.getvalue()
                    
                    st.success("Berhasil menyisipkan data ke dalam audio!")
                    
                    col_res3, col_res4 = st.columns(2)
                    with col_res3:
                        st.audio(audio_bytes, format="audio/wav")
                    with col_res4:
                        st.download_button("⬇️ Download Audio Terproteksi", data=audio_bytes, file_name="CryptoMark_Stego.wav", mime="audio/wav")

with tab2:
    st.header("Verifikasi Kepemilikan Aset")
    tipe_media_cek = st.radio("Pilih Tipe Aset untuk Diverifikasi:", ["🖼️ Gambar (PNG)", "🎵 Audio BGM (WAV)"], horizontal=True, key="cek_radio")
    
    col3, col4 = st.columns(2)
    with col3:
        cek_stego_key = st.number_input("Masukkan Stego-Key", value=123456, step=1, key="cek_key")
        
    if tipe_media_cek == "🖼️ Gambar (PNG)":
        with col3:
            stego_upload = st.file_uploader("Unggah Aset Curian (Stego PNG)", type=["png"], key="stego_up_img")
            ori_upload = st.file_uploader("Unggah Aset Referensi Original (PNG)", type=["png"], key="ori_up_img")
            
        if stego_upload and ori_upload:
            stego_raw = stego_upload.read()
            ori_raw = ori_upload.read()
            
            # DETEKTOR FILE KEMBAR (Mencegah Error Zero Division sebelum terjadi)
            if stego_raw == ori_raw:
                st.error("❌ **FILE IDENTIK TERDETEKSI!** Kamu mengunggah file yang sama persis di kedua kotak. Silakan letakkan aset curian di atas, dan referensi murni di bawah.")
            else:
                if st.button("🔍 Ekstrak Lisensi Gambar", type="primary"):
                    with st.spinner('Mengekstrak derau digital...'):
                        stego_bytes = np.asarray(bytearray(stego_raw), dtype=np.uint8)
                        stego_img_check = cv2.imdecode(stego_bytes, cv2.IMREAD_UNCHANGED)
                        
                        ori_bytes = np.asarray(bytearray(ori_raw), dtype=np.uint8)
                        ori_img_check = cv2.imdecode(ori_bytes, cv2.IMREAD_UNCHANGED)
                        
                        if stego_img_check.shape != ori_img_check.shape:
                            st.error(f"❌ **Mismatch Terdeteksi!** Dimensi stego {stego_img_check.shape} tidak sama dengan original {ori_img_check.shape}.")
                        else:
                            # === SMART FIREWALL: CEK PERBEDAAN VISUAL (MSE) ===
                            mse_val = np.mean((stego_img_check.astype("float") - ori_img_check.astype("float")) ** 2)
                            
                            # Jika perbedaan terlalu besar (bukan sekadar noise steganografi)
                            if mse_val > 10: 
                                st.error(f"❌ **AKSES DITOLAK!** Gambar referensi bukan pasangan asli. Tingkat perbedaan piksel terlalu ekstrem (MSE: {mse_val:.2f}).")
                            else:
                                # ... (lanjutkan ke panjang_pesan_standar = 512, dst)
                                panjang_pesan_standar = 512 
                                derau_cek = generate_bbs_noise(cek_stego_key, panjang_pesan_standar)
                                ori_channel_biru = ori_img_check[:, :, 0].copy()
                                alpha_img_cek = 1
                                ori_channel_biru = np.clip(ori_channel_biru, alpha_img_cek, 255 - alpha_img_cek)
                                biner_ekstrak = extract_watermark_image(stego_img_check[:, :, 0], ori_channel_biru, derau_cek, panjang_pesan_standar, alpha=alpha_img_cek)
                            
                            try:
                                c1_eks, c2_eks = binary_to_ciphertext(biner_ekstrak)
                                teks_terbongkar = decrypt(st.session_state.priv_key, st.session_state.pub_key, c1_eks, c2_eks)
                                
                                if '\ufffd' in teks_terbongkar or not teks_terbongkar.isprintable() or teks_terbongkar.strip() == "":
                                    raise ValueError("Sampah digital")
                                    
                                st.success("✅ Ekstraksi Berhasil!")
                                st.metric(label="Lisensi Tersembunyi Ditemukan:", value=teks_terbongkar)
                                st.balloons()
                                
                            except Exception as e:
                                st.error("❌ AKSES DITOLAK: Gambar referensi salah pasangan, atau Stego-Key tidak cocok!")

    else:
        with col3:
            stego_audio_up = st.file_uploader("Unggah Aset Curian (Stego WAV)", type=["wav"], key="stego_up_aud")
            ori_audio_up = st.file_uploader("Unggah Aset Referensi Original (WAV)", type=["wav"], key="ori_up_aud")
            alpha_audio_cek = st.slider("Nilai Alpha saat proteksi", min_value=1, max_value=50, value=10, key="alpha_cek")

        if stego_audio_up and ori_audio_up:
            stego_raw_aud = stego_audio_up.read()
            ori_raw_aud = ori_audio_up.read()
            
            if stego_raw_aud == ori_raw_aud:
                st.error("❌ **FILE IDENTIK TERDETEKSI!** Kamu mengunggah file audio yang sama persis di kedua kotak.")
            else:
                if st.button("🔍 Ekstrak Lisensi Audio", type="primary"):
                    with st.spinner('Mengekstrak sinyal dari gelombang suara...'):
                        
                        # Reset pointer file audio setelah dibaca read()
                        stego_audio_up.seek(0)
                        ori_audio_up.seek(0)
                        
                        sr_stego, stego_aud_data = wav.read(stego_audio_up)
                        sr_ori, ori_aud_data = wav.read(ori_audio_up)
                        
                        if stego_aud_data.shape != ori_aud_data.shape:
                            st.error(f"❌ **Mismatch Terdeteksi!** Ukuran audio stego tidak sama dengan original.")
                        else:
                            is_stereo = len(stego_aud_data.shape) > 1
                            stego_channel_check = stego_aud_data[:, 0] if is_stereo else stego_aud_data
                            ori_channel_check = ori_aud_data[:, 0] if len(ori_aud_data.shape) > 1 else ori_aud_data
                            
                            panjang_pesan_standar = 512
                            derau_cek = generate_bbs_noise(cek_stego_key, panjang_pesan_standar)
                            
                            biner_ekstrak = extract_watermark_audio(stego_channel_check, ori_channel_check, derau_cek, panjang_pesan_standar, alpha=alpha_audio_cek)
                            
                            try:
                                c1_eks, c2_eks = binary_to_ciphertext(biner_ekstrak)
                                teks_terbongkar = decrypt(st.session_state.priv_key, st.session_state.pub_key, c1_eks, c2_eks)
                                
                                if '\ufffd' in teks_terbongkar or not teks_terbongkar.isprintable() or teks_terbongkar.strip() == "":
                                    raise ValueError("Sampah digital")
                                    
                                st.success("✅ Ekstraksi Audio Berhasil!")
                                st.metric(label="Lisensi Tersembunyi Ditemukan:", value=teks_terbongkar)
                                st.balloons()
                                
                            except Exception as e:
                                st.error("❌ AKSES DITOLAK: Audio referensi salah pasangan, atau Stego-Key/Alpha tidak cocok!")