-- ---------------------------------------------------------------------
-- 6. Penyimpanan file (model .pkl & foto dokumentasi) di dalam database,
--    agar tetap ada di hosting yang disknya tidak permanen (mis. Render).
--    Aman dijalankan berulang (IF NOT EXISTS).
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS tabel_file (
  nama_file   VARCHAR(255) NOT NULL COMMENT 'sama dengan path_file_model / foto_dokumentasi',
  jenis       ENUM('model','foto') NOT NULL,
  mime_type   VARCHAR(100) NOT NULL,
  ukuran      INT UNSIGNED NOT NULL,
  isi         LONGBLOB     NOT NULL,
  created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (nama_file),
  KEY idx_file_jenis (jenis)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
