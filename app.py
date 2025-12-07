import streamlit as st
import pandas as pd
import numpy as np
import io
import matplotlib.pyplot as plt

st.set_page_config(page_title="TOPSIS - Pemilihan Teknologi Smart City", layout="wide")

# ------------------------
# Simple auth (hard-coded)
# ------------------------
# Dua akun yang diizinkan:
# 1) admin / admin123
# 2) superus / superusr123
CREDENTIALS = {
    "Admin": "admin123",
    "Superus": "superus123",
}

# Initialize session state keys if belum ada
if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False
if "username" not in st.session_state:
    st.session_state["username"] = ""

def do_login(username, password):
    if username in CREDENTIALS and CREDENTIALS[username] == password:
        st.session_state["logged_in"] = True
        st.session_state["username"] = username
        st.success(f"Login berhasil. Selamat datang, {username}!")
        st.experimental_rerun()
    else:
        st.session_state["logged_in"] = False
        st.error("Username atau password salah. Coba lagi.")

def do_logout():
    st.session_state["logged_in"] = False
    st.session_state["username"] = ""
    st.experimental_rerun()

# If not logged in => show login form (centered)
if not st.session_state["logged_in"]:
    st.title("Aplikasi TOPSIS — Login")
    st.markdown("Silakan masuk menggunakan username & password yang telah diberikan.")

    with st.form("login_form", clear_on_submit=False):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Login")
        if submitted:
            do_login(username.strip(), password)

    st.stop()  # berhenti agar bagian aplikasi utama tidak dieksekusi sebelum login

# -------------------------------------------------------------------
# Setelah login: tampilkan aplikasi
# -------------------------------------------------------------------
# Tambahkan tombol logout di sidebar
st.sidebar.write(f"Login Sebagai : **{st.session_state['username']}**")
if st.sidebar.button("Logout"):
    do_logout()

st.title("Penerapan Metode TOPSIS untuk Pemilihan Teknologi Informasi (Smart City)")
st.markdown(
    """
    Aplikasi ini menerapkan metode **TOPSIS** untuk membantu pengambilan keputusan
    dalam memilih teknologi informasi yang tepat untuk pengembangan *Smart City*
    yang efektif dan berkelanjutan. Masukkan kriteria, bobot, dan alternatif.
    """
)

# --- Sidebar: Input umum ---
st.sidebar.header("Input Data")
input_method = st.sidebar.radio("Metode input data:", ["Contoh & Edit Manual", "Upload CSV"])

# Helper: contoh dataset
def contoh_dataset():
    data = {
        'Alternatif': ['Teknologi A', 'Teknologi B', 'Teknologi C'],
        'Biaya (Juta IDR)': [1200, 900, 1500],
        'Skalabilitas (Skor 1-10)': [8, 7, 9],
        'Keamanan (Skor 1-10)': [7, 9, 8],
        'Konsumsi Energi (KWh)': [4000, 2500, 5000],
        'Dukungan Lingkungan (Skor 1-10)': [6, 8, 7]
    }
    return pd.DataFrame(data)

# If upload csv
uploaded = None
if input_method == "Upload CSV":
    uploaded = st.sidebar.file_uploader("Upload file CSV (Kolom pertama = nama alternatif, kolom selanjutnya = kriteria)", type=['csv'])

# --- Read data frame ---
if input_method == "Upload CSV" and uploaded is not None:
    try:
        df_raw = pd.read_csv(uploaded)
        st.success("CSV berhasil diunggah. Pastikan kolom pertama berisi nama alternatif.")
    except Exception as e:
        st.error(f"Gagal membaca CSV: {e}")
        df_raw = contoh_dataset()
elif input_method == "Upload CSV" and uploaded is None:
    st.info("Unggah CSV atau pilih 'Contoh & Edit Manual' untuk mulai dengan data contoh.")
    df_raw = contoh_dataset()
else:
    df_raw = contoh_dataset()

# Editable table using st.data_editor (replacement for experimental_data_editor)
# Make the leftmost index show as 'No' = 1,2,... so users see row numbers
df_raw_for_editor = df_raw.copy()
df_raw_for_editor.index = range(1, df_raw_for_editor.shape[0] + 1)
df_raw_for_editor.index.name = 'No'

try:
    df_edited = st.data_editor(df_raw_for_editor, num_rows="dynamic")
except Exception:
    # fallback for older streamlit versions (or if data_editor not available)
    df_edited = df_raw_for_editor.copy()

# After editing, ensure we have a dataframe and reset index so 'No' becomes a column for display/processing
if df_edited is not None:
    try:
        df_edited_reset = df_edited.reset_index()
    except Exception:
        df_edited_reset = df_edited.copy()
else:
    df_edited_reset = df_raw.copy()  # fallback

# Show a preview with 'No' explicitly inserted if it's not present
if 'No' not in df_edited_reset.columns:
    df_with_no = df_edited_reset.copy()
    df_with_no.insert(0, 'No', range(1, df_with_no.shape[0] + 1))
else:
    df_with_no = df_edited_reset.copy()

st.write("**Preview Tabel:**")
st.dataframe(df_with_no)

# Use df_edited_reset (which has 'No' as first column) for further processing
# Validate
if df_edited_reset is None or df_edited_reset.shape[0] < 2 or df_edited_reset.shape[1] < 2:
    st.warning("Tolong masukkan minimal 2 alternatif dan minimal 1 kriteria. Lengkapi tabel terlebih dahulu.")

# Extract alternatives and criteria if possible
if df_edited_reset is not None and df_edited_reset.shape[1] >= 2:
    # If 'No' is present as first column, alternatives are in the next column
    if df_edited_reset.columns[0] == 'No':
        alternatives = df_edited_reset.iloc[:, 1].astype(str).tolist()
        criteria_names = df_edited_reset.columns[2:].tolist() if df_edited_reset.shape[1] > 2 else []
        criteria_matrix = df_edited_reset.iloc[:, 2:].apply(pd.to_numeric, errors='coerce') if df_edited_reset.shape[1] > 2 else pd.DataFrame()
    else:
        alternatives = df_edited_reset.iloc[:, 0].astype(str).tolist()
        criteria_names = df_edited_reset.columns[1:].tolist()
        criteria_matrix = df_edited_reset.iloc[:, 1:].apply(pd.to_numeric, errors='coerce')
else:
    alternatives = []
    criteria_names = []
    criteria_matrix = pd.DataFrame()

# --- Input bobot dan jenis kriteria ---
st.sidebar.header("Bobot & Tipe Kriteria")
st.sidebar.markdown("Masukkan bobot (skala bebas). Akan dinormalisasi otomatis. Pilih apakah kriteria 'Benefit' atau 'Cost'.")

weights = []
impacts = []

if len(criteria_names) > 0:
    st.sidebar.subheader("Kriteria terdeteksi")
    for i, crit in enumerate(criteria_names):
        col1, col2 = st.sidebar.columns([2,1])
        with col1:
            # default weight 1.0
            w = st.number_input(f"Bobot - {crit}", min_value=0.0, value=1.0, step=0.1, key=f"w_{i}")
        with col2:
            impact = st.selectbox(f"Tipe - {crit}", options=["Benefit", "Cost"], key=f"impact_{i}")
        weights.append(w)
        impacts.append(impact)
else:
    st.sidebar.info("Belum ada kriteria terdeteksi. Tambahkan kolom kriteria di tabel.")

# Button trigger: hitung hanya ketika user klik
run_topsis = st.sidebar.button("Hitung TOPSIS")

# Compute only when button pressed
if run_topsis:
    # Basic validations
    if len(criteria_names) == 0:
        st.error("Tidak ada kriteria untuk dihitung. Tambahkan kriteria di tabel.")
    elif len(alternatives) < 2:
        st.error("Dibutuhkan minimal 2 alternatif.")
    else:
        # Check for non-numeric cells
        if isinstance(criteria_matrix, pd.DataFrame) and criteria_matrix.isnull().values.any():
            st.error("Terdapat sel kriteria yang kosong atau bukan angka. Perbaiki tabel sebelum menghitung.")
        else:
            weights = np.array(weights, dtype=float)
            if weights.sum() == 0:
                st.warning("Jumlah bobot adalah 0 — bobot akan diset equal secara otomatis.")
                weights = np.ones_like(weights)
            weights_norm = weights / weights.sum()

            # Show normalized weights in sidebar
            st.sidebar.markdown("**Bobot ternormalisasi:**")
            for n, w in zip(criteria_names, weights_norm):
                st.sidebar.write(f"- {n}: {w:.3f}")

            # TOPSIS steps
            A = criteria_matrix.values.astype(float)  # shape (m, n)
            # Step 1: Normalisasi matriks (vector normalization)
            norm = np.linalg.norm(A, axis=0)
            norm[norm == 0] = 1e-12
            R = A / norm

            # Step 2: Weighted normalized decision matrix
            V = R * weights_norm[np.newaxis, :]

            # Step 3: Determine ideal and negative-ideal solutions
            ideal = np.zeros(V.shape[1])
            negative_ideal = np.zeros(V.shape[1])
            for j, impact in enumerate(impacts):
                if impact == 'Benefit':
                    ideal[j] = V[:, j].max()
                    negative_ideal[j] = V[:, j].min()
                else:  # Cost
                    ideal[j] = V[:, j].min()
                    negative_ideal[j] = V[:, j].max()

            # Step 4: Separation measures
            S_plus = np.sqrt(((V - ideal) ** 2).sum(axis=1))
            S_minus = np.sqrt(((V - negative_ideal) ** 2).sum(axis=1))

            # Step 5: Closeness coefficient
            with np.errstate(divide='ignore', invalid='ignore'):
                C = S_minus / (S_plus + S_minus)
            C = np.nan_to_num(C, nan=0.0)

            # Prepare results dataframe
            results = pd.DataFrame({
                'Alternatif': alternatives,
                'Skor_TOPSIS': C
            })
            results['Ranking'] = results['Skor_TOPSIS'].rank(ascending=False, method='dense').astype(int)
            results = results.sort_values(by='Skor_TOPSIS', ascending=False).reset_index(drop=True)

            # Show intermediate matrices as expandable
            with st.expander("Lihat Matriks Keputusan (Input)", expanded=False):
                st.dataframe(df_edited)
            with st.expander("Matriks Normalisasi (R)", expanded=False):
                df_R = pd.DataFrame(R, columns=criteria_names)
                df_R.insert(0, 'Alternatif', alternatives)
                st.dataframe(df_R)
            with st.expander("Matriks Terbobot (V)", expanded=False):
                df_V = pd.DataFrame(V, columns=criteria_names)
                df_V.insert(0, 'Alternatif', alternatives)
                st.dataframe(df_V)
            with st.expander("Ideal & Negative Ideal", expanded=False):
                df_ideals = pd.DataFrame({'Kriteria': criteria_names, 'Ideal': ideal, 'Negative Ideal': negative_ideal})
                st.dataframe(df_ideals)
            with st.expander("Jarak ke Ideal (+) dan Negatif (-)", expanded=False):
                df_sep = pd.DataFrame({'Alternatif': alternatives, 'S+': S_plus, 'S-': S_minus})
                st.dataframe(df_sep)

            # Show final ranking
            col1, col2 = st.columns([2,1])
            with col1:
                st.markdown("### Tabel Hasil dan Ranking")
                st.dataframe(results)

            with col2:
                st.markdown("### Visualisasi Skor TOPSIS")
                fig, ax = plt.subplots()
                ax.bar(results['Alternatif'], results['Skor_TOPSIS'])
                ax.set_ylabel('Skor TOPSIS (Closeness Coefficient)')
                ax.set_ylim(0,1)
                for i, v in enumerate(results['Skor_TOPSIS']):
                    ax.text(i, v + 0.02, f"{v:.3f}", ha='center')
                st.pyplot(fig)

            # Download results
            csv_buffer = io.StringIO()
            results.to_csv(csv_buffer, index=False)
            st.download_button(label='Unduh Hasil (CSV)', data=csv_buffer.getvalue(), file_name='hasil_topsis_smartcity.csv', mime='text/csv')

            # Notes and interpretation
            st.markdown("---")
            st.markdown("#### Petunjuk Interpretasi")

            st.markdown(
                """
                <ul>
                    <li>Skor TOPSIS berada pada rentang 0–1; semakin mendekati 1 semakin baik (lebih dekat ke solusi ideal).</li>
                    <li>Periksa kriteria bertipe 'Cost' untuk memastikan skala yang benar (nilai lebih kecil lebih baik).</li>
                    <li>Bobot akan dinormalisasi; semakin besar bobot semakin berpengaruh.</li>
                </ul>
                """,
                unsafe_allow_html=True
            )

            st.markdown("---")

st.caption("Dibuat dengan Streamlit — Sesuaikan kriteria, bobot, dan data alternatif sesuai kebutuhan penelitian atau tugas Anda.")

# Footer: cara menjalankan
st.sidebar.markdown("---")
st.sidebar.markdown("**Cara menjalankan:** simpan file ini (mis. app.py) lalu jalankan `streamlit run app.py` pada terminal.")

