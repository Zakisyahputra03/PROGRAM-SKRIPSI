-- =====================================================================
-- SIPRIJA - Sistem Prediksi Prioritas Penanganan Jalan
-- Dinas Pekerjaan Umum dan Penataan Ruang Kota Padang
-- Skema database (MySQL 8.4 / kompatibel MariaDB 10.4+)
-- =====================================================================

CREATE DATABASE IF NOT EXISTS siprija
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE siprija;

SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS tabel_hasil_prediksi;
DROP TABLE IF EXISTS tabel_model;
DROP TABLE IF EXISTS tabel_kerusakan;
DROP TABLE IF EXISTS tabel_ruas_jalan;
DROP TABLE IF EXISTS tabel_user;
DROP TABLE IF EXISTS tabel_file;
SET FOREIGN_KEY_CHECKS = 1;

-- ---------------------------------------------------------------------
-- 1. Pengguna
-- ---------------------------------------------------------------------
CREATE TABLE tabel_user (
  id_user               INT UNSIGNED NOT NULL AUTO_INCREMENT,
  username              VARCHAR(50)  NOT NULL,
  password_hash         VARCHAR(255) NOT NULL,
  nama_lengkap          VARCHAR(100) NOT NULL,
  email                 VARCHAR(100) NULL,
  role                  ENUM('admin','user') NOT NULL DEFAULT 'user',
  wajib_ganti_password  TINYINT(1)   NOT NULL DEFAULT 0,
  created_at            DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_login            DATETIME     NULL,
  PRIMARY KEY (id_user),
  UNIQUE KEY uq_user_username (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------
-- 2. Ruas jalan
-- ---------------------------------------------------------------------
CREATE TABLE tabel_ruas_jalan (
  id_ruas          INT UNSIGNED NOT NULL AUTO_INCREMENT,
  kode_ruas        VARCHAR(20)  NOT NULL,
  nama_ruas        VARCHAR(150) NOT NULL,
  panjang_ruas     DECIMAL(10,2) NULL COMMENT 'meter',
  lebar_jalan      DECIMAL(6,2)  NULL COMMENT 'meter',
  jenis_permukaan  ENUM('Aspal','Beton','Paving Block') NOT NULL,
  fungsi_jalan     ENUM('Arteri','Kolektor','Lokal','Lingkungan') NOT NULL,
  kecamatan        VARCHAR(50)  NOT NULL,
  kelurahan        VARCHAR(50)  NULL,
  koordinat_awal   VARCHAR(50)  NULL COMMENT 'lat,lng',
  koordinat_akhir  VARCHAR(50)  NULL COMMENT 'lat,lng',
  created_at       DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at       DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id_ruas),
  UNIQUE KEY uq_ruas_kode (kode_ruas),
  KEY idx_ruas_kecamatan (kecamatan),
  KEY idx_ruas_fungsi (fungsi_jalan),
  KEY idx_ruas_nama (nama_ruas)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------
-- 3. Data kerusakan (hasil survei)
-- ---------------------------------------------------------------------
CREATE TABLE tabel_kerusakan (
  id_kerusakan          INT UNSIGNED NOT NULL AUTO_INCREMENT,
  id_ruas               INT UNSIGNED NOT NULL,
  tanggal_survei        DATE         NOT NULL,
  jenis_kerusakan       ENUM('Retak','Lubang','Alur','Amblas','Bergelombang') NOT NULL,
  tingkat_kerusakan     ENUM('Ringan','Sedang','Berat') NOT NULL,
  panjang_kerusakan     DECIMAL(10,2) NOT NULL COMMENT 'meter',
  lebar_kerusakan       DECIMAL(6,2)  NULL COMMENT 'meter',
  persentase_kerusakan  DECIMAL(5,2)  NOT NULL COMMENT 'persen 0-100',
  volume_lalu_lintas    INT UNSIGNED  NOT NULL COMMENT 'kendaraan/hari',
  riwayat_penanganan    ENUM('Belum Pernah','Pemeliharaan Rutin','Pemeliharaan Berkala','Rehabilitasi') NOT NULL,
  prioritas             ENUM('Tinggi','Sedang','Rendah') NULL COMMENT 'label aktual, NULL = belum berlabel',
  foto_dokumentasi      VARCHAR(255) NULL,
  keterangan            TEXT         NULL,
  id_surveyor           INT UNSIGNED NULL,
  created_at            DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id_kerusakan),
  KEY idx_kerusakan_ruas (id_ruas),
  KEY idx_kerusakan_tanggal (tanggal_survei),
  KEY idx_kerusakan_tingkat (tingkat_kerusakan),
  KEY idx_kerusakan_prioritas (prioritas),
  KEY idx_kerusakan_surveyor (id_surveyor),
  CONSTRAINT fk_kerusakan_ruas FOREIGN KEY (id_ruas)
    REFERENCES tabel_ruas_jalan (id_ruas) ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT fk_kerusakan_surveyor FOREIGN KEY (id_surveyor)
    REFERENCES tabel_user (id_user) ON UPDATE CASCADE ON DELETE SET NULL,
  CONSTRAINT chk_persentase CHECK (persentase_kerusakan BETWEEN 0 AND 100)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------
-- 4. Model Naive Bayes hasil training
-- ---------------------------------------------------------------------
CREATE TABLE tabel_model (
  id_model              INT UNSIGNED NOT NULL AUTO_INCREMENT,
  nama_model            VARCHAR(100) NOT NULL,
  deskripsi             TEXT         NULL,
  tanggal_training      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  rasio_split           VARCHAR(10)  NOT NULL DEFAULT '80:20',
  jumlah_data_training  INT UNSIGNED NOT NULL,
  jumlah_data_testing   INT UNSIGNED NOT NULL,
  accuracy              DECIMAL(6,4) NOT NULL,
  precision_tinggi      DECIMAL(6,4) NULL,
  recall_tinggi         DECIMAL(6,4) NULL,
  f1_tinggi             DECIMAL(6,4) NULL,
  precision_sedang      DECIMAL(6,4) NULL,
  recall_sedang         DECIMAL(6,4) NULL,
  f1_sedang             DECIMAL(6,4) NULL,
  precision_rendah      DECIMAL(6,4) NULL,
  recall_rendah         DECIMAL(6,4) NULL,
  f1_rendah             DECIMAL(6,4) NULL,
  precision_macro       DECIMAL(6,4) NULL,
  recall_macro          DECIMAL(6,4) NULL,
  f1_macro              DECIMAL(6,4) NULL,
  confusion_matrix      LONGTEXT     NOT NULL COMMENT 'JSON',
  detail_training       LONGTEXT     NULL COMMENT 'JSON: prior, preprocessing, report',
  path_file_model       VARCHAR(255) NOT NULL,
  status                ENUM('aktif','arsip') NOT NULL DEFAULT 'arsip',
  id_user               INT UNSIGNED NULL,
  PRIMARY KEY (id_model),
  KEY idx_model_status (status),
  CONSTRAINT fk_model_user FOREIGN KEY (id_user)
    REFERENCES tabel_user (id_user) ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------
-- 5. Hasil prediksi
-- ---------------------------------------------------------------------
CREATE TABLE tabel_hasil_prediksi (
  id_prediksi          INT UNSIGNED NOT NULL AUTO_INCREMENT,
  id_kerusakan         INT UNSIGNED NULL COMMENT 'NULL = prediksi manual',
  id_model             INT UNSIGNED NOT NULL,
  input_data           LONGTEXT     NOT NULL COMMENT 'JSON',
  prioritas_prediksi   ENUM('Tinggi','Sedang','Rendah') NOT NULL,
  probabilitas_tinggi  DECIMAL(7,6) NOT NULL,
  probabilitas_sedang  DECIMAL(7,6) NOT NULL,
  probabilitas_rendah  DECIMAL(7,6) NOT NULL,
  tanggal_prediksi     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  id_user              INT UNSIGNED NULL,
  keterangan           VARCHAR(255) NULL,
  PRIMARY KEY (id_prediksi),
  KEY idx_prediksi_kerusakan (id_kerusakan),
  KEY idx_prediksi_model (id_model),
  KEY idx_prediksi_tanggal (tanggal_prediksi),
  KEY idx_prediksi_prioritas (prioritas_prediksi),
  KEY idx_prediksi_user (id_user),
  CONSTRAINT fk_prediksi_kerusakan FOREIGN KEY (id_kerusakan)
    REFERENCES tabel_kerusakan (id_kerusakan) ON UPDATE CASCADE ON DELETE CASCADE,
  CONSTRAINT fk_prediksi_model FOREIGN KEY (id_model)
    REFERENCES tabel_model (id_model) ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT fk_prediksi_user FOREIGN KEY (id_user)
    REFERENCES tabel_user (id_user) ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------
-- 6. Penyimpanan file (model .pkl & foto dokumentasi) di dalam database,
--    agar tetap ada di hosting yang disknya tidak permanen (mis. Render).
--    Aman dijalankan berulang (IF NOT EXISTS).
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS tabel_file (
  nama_file   VARCHAR(255) NOT NULL COMMENT 'sama dengan path_file_model / foto_dokumentasi',
  jenis       ENUM('model','foto','import') NOT NULL COMMENT 'import = pratinjau import sementara',
  mime_type   VARCHAR(100) NOT NULL,
  ukuran      INT UNSIGNED NOT NULL,
  isi         LONGBLOB     NOT NULL,
  created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (nama_file),
  KEY idx_file_jenis (jenis)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
