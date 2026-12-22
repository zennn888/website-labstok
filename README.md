# LabStock — Sistem Informasi Inventaris Laboratorium

## Stack
- Frontend: HTML, CSS, JavaScript
- Backend: Python Flask REST API
- Database: MySQL/MariaDB melalui Laragon

## 1. Siapkan database di Laragon
1. Jalankan Laragon dan klik **Start All**.
2. Buka HeidiSQL atau phpMyAdmin.
3. Import file `database/lab_inventaris.sql` (file ini membuat database `lab_inventaris`, tabel, relasi, indeks, dan data contoh).
4. Default Laragon biasanya host `127.0.0.1`, port `3306`, user `root`, password kosong. Jika konfigurasi Anda berbeda, ubah environment variable `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`.

## 2. Jalankan Flask
```bash
python -m venv .venv
# Windows CMD
.venv\Scripts\activate
# PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```
Buka `http://127.0.0.1:5000`. Buat akun lewat menu Register.

## 3. Cek koneksi API
Buka `http://127.0.0.1:5000/api/health`. Jika sukses, response memuat `database: MySQL` dan `status: connected`.

## 4. Endpoint API
Base URL: `http://127.0.0.1:5000/api`

| Method | Endpoint | Keterangan |
|---|---|---|
| GET | `/health` | Cek koneksi MySQL |
| GET | `/auth/me` | Status sesi login |
| POST | `/auth/register` | Registrasi akun |
| POST | `/auth/login` | Login |
| POST | `/auth/logout` | Logout |
| GET | `/dashboard` | Statistik dashboard |
| GET, POST | `/barang` | List dan tambah barang |
| PUT, DELETE | `/barang/{id}` | Ubah dan hapus barang |
| GET, POST | `/kategori` | List dan tambah kategori |
| PUT, DELETE | `/kategori/{id}` | Ubah dan hapus kategori |
| GET, POST | `/peminjaman` | List dan buat peminjaman |
| POST | `/peminjaman/{id}/kembali` | Pengembalian barang |

Endpoint selain health dan auth publik membutuhkan session login (cookie). API menerima dan mengembalikan JSON.

### Contoh register
```json
POST /api/auth/register
{"nama":"Admin Lab","email":"admin@example.com","password":"password123"}
```

### Contoh tambah barang
```json
POST /api/barang
{"kode":"LAB-007","nama":"Termometer Digital","kategori_id":1,"jenis":"Alat","lokasi":"Lab Kimia","kondisi":"Baik","stok":10,"stok_min":2,"satuan":"Unit"}
```

## Catatan keamanan
- Password pengguna di-hash menggunakan Werkzeug.
- Ganti `LABSTOCK_SECRET` sebelum deployment.
- Konfigurasi default `root` tanpa password hanya untuk lingkungan Laragon lokal. Gunakan user database khusus dan password kuat untuk penggunaan jaringan/produksi.
- Saat ini semua akun register mendapat role `Admin`; pembatasan akses per role belum diterapkan.
