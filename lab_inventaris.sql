CREATE DATABASE IF NOT EXISTS lab_inventaris
CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE lab_inventaris;

CREATE TABLE IF NOT EXISTS users (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
  nama VARCHAR(120) NOT NULL,
  email VARCHAR(190) NOT NULL UNIQUE,
  password VARCHAR(255) NOT NULL,
  role VARCHAR(30) NOT NULL DEFAULT 'Admin',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS kategori (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
  nama VARCHAR(100) NOT NULL UNIQUE,
  deskripsi TEXT NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS barang (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
  kode VARCHAR(50) NOT NULL UNIQUE,
  nama VARCHAR(160) NOT NULL,
  kategori_id BIGINT UNSIGNED NULL,
  jenis VARCHAR(50) NOT NULL DEFAULT 'Alat',
  lokasi VARCHAR(120) NULL,
  kondisi VARCHAR(60) NOT NULL DEFAULT 'Baik',
  stok INT UNSIGNED NOT NULL DEFAULT 0,
  stok_min INT UNSIGNED NOT NULL DEFAULT 1,
  satuan VARCHAR(30) NOT NULL DEFAULT 'Unit',
  CONSTRAINT fk_barang_kategori FOREIGN KEY (kategori_id) REFERENCES kategori(id) ON UPDATE CASCADE ON DELETE SET NULL,
  INDEX idx_barang_nama (nama), INDEX idx_barang_stok (stok, stok_min)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS peminjaman (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
  kode_pinjam VARCHAR(50) NOT NULL UNIQUE,
  peminjam VARCHAR(120) NOT NULL,
  unit VARCHAR(120) NULL,
  tanggal_pinjam DATE NOT NULL,
  tanggal_kembali DATE NOT NULL,
  status ENUM('Dipinjam','Dikembalikan') NOT NULL DEFAULT 'Dipinjam',
  catatan TEXT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_peminjaman_status (status)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS detail_pinjam (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
  peminjaman_id BIGINT UNSIGNED NOT NULL,
  barang_id BIGINT UNSIGNED NOT NULL,
  jumlah INT UNSIGNED NOT NULL,
  CONSTRAINT fk_detail_peminjaman FOREIGN KEY (peminjaman_id) REFERENCES peminjaman(id) ON UPDATE CASCADE ON DELETE CASCADE,
  CONSTRAINT fk_detail_barang FOREIGN KEY (barang_id) REFERENCES barang(id) ON UPDATE CASCADE ON DELETE RESTRICT,
  INDEX idx_detail_barang (barang_id)
) ENGINE=InnoDB;

-- Data kategori dan inventaris contoh. Aman dijalankan sekali pada database baru.
INSERT IGNORE INTO kategori (nama,deskripsi) VALUES
('Alat Ukur','Instrumen pengukuran laboratorium'),
('Peralatan Gelas','Gelas dan wadah praktikum'),
('Elektronik','Perangkat listrik dan elektronik'),
('Keselamatan','Perlengkapan keselamatan kerja');

INSERT IGNORE INTO barang (kode,nama,kategori_id,jenis,lokasi,kondisi,stok,stok_min,satuan)
SELECT 'LAB-001','Mikroskop Binokuler',id,'Alat','Lab Biologi','Baik',8,2,'Unit' FROM kategori WHERE nama='Alat Ukur';
INSERT IGNORE INTO barang (kode,nama,kategori_id,jenis,lokasi,kondisi,stok,stok_min,satuan)
SELECT 'LAB-002','Multimeter Digital',id,'Alat','Lab Fisika','Baik',12,3,'Unit' FROM kategori WHERE nama='Elektronik';
INSERT IGNORE INTO barang (kode,nama,kategori_id,jenis,lokasi,kondisi,stok,stok_min,satuan)
SELECT 'LAB-003','Gelas Ukur 100 ml',id,'Bahan','Lab Kimia','Baik',25,5,'Pcs' FROM kategori WHERE nama='Peralatan Gelas';
INSERT IGNORE INTO barang (kode,nama,kategori_id,jenis,lokasi,kondisi,stok,stok_min,satuan)
SELECT 'LAB-004','Neraca Digital',id,'Alat','Lab Kimia','Perlu Kalibrasi',4,2,'Unit' FROM kategori WHERE nama='Alat Ukur';
INSERT IGNORE INTO barang (kode,nama,kategori_id,jenis,lokasi,kondisi,stok,stok_min,satuan)
SELECT 'LAB-005','APD Laboratorium',id,'Bahan','Gudang Utama','Baik',30,10,'Set' FROM kategori WHERE nama='Keselamatan';
INSERT IGNORE INTO barang (kode,nama,kategori_id,jenis,lokasi,kondisi,stok,stok_min,satuan)
SELECT 'LAB-006','Hot Plate',id,'Alat','Lab Kimia','Rusak Ringan',2,1,'Unit' FROM kategori WHERE nama='Elektronik';
