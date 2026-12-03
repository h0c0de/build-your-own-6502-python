# Catatan Build 52 — Emulator CPU 6502

## Irisan 1 — Inti CPU

Konsep inti: seluruh CPU adalah satu tabel opcode → (mnemonik,
mode) plus satu fungsi langkah. Mode pengalamatan dipisahkan
dari semantik operasi: `_alamat()` menghitung alamat efektif
sekali, lalu operasi membaca/menulis lewat alamat itu. Dengan
pemisahan ini 151 opcode runtuh menjadi ±56 mnemonik.

Temuan: empat dari lima kegagalan pertama bukan di emulator,
melainkan di program ujiku sendiri — operand `JMP *` yang
salah hitung alamatnya (mendarat di tengah instruksi). Pola
yang sama dengan build 45 (ELF): harness uji adalah tersangka
pertama yang sehat.

## Irisan 2 — Uji fungsional Dormann

Konsep inti: uji Dormann adalah program 6502 yang menguji
6502 — setiap instruksi dan kombinasi flag diperiksa oleh
program itu sendiri, dan kegagalan berhenti di jebakan
`JMP *` pada alamat yang menunjuk tes yang gagal. Lulus
berarti PC mencapai jebakan sukses `$3469`.

Hasil: **30.646.177 instruksi, PC akhir `$3469`** — jumlah
instruksi persis sama dengan yang dilaporkan implementasi
rujukan lain, jadi bukan sekadar "berhenti di tempat yang
benar" melainkan menempuh jalan yang sama persis. Waktu
jalan ±41 detik dengan Python murni (±0,75 juta instruksi/
detik) — cukup untuk uji regresi, bukan untuk emulasi
real-time.

Yang paling menegangkan dari uji ini: ia memakai instruksi
sebelum mengujinya (bootstrap), jadi satu bug kecil di
instruksi awal menggagalkan semuanya jauh dari penyebabnya.
Bahwa run pertama langsung lulus utuh adalah bukti tabel
opcode dan mode pengalamatan benar sejak awal.

## Irisan 3 — Keunikan NMOS

- **Mode desimal:** ADC/SBC BCD NMOS menghitung flag N/V/Z
  dari hasil *biner* antara, bukan dari hasil BCD akhir —
  keanehan terdokumentasi yang tetap kupasang. Uji: ratusan
  pasangan BCD melawan rujukan yang dihitung lewat aritmetika
  desimal Python biasa (konversi ke/dari BCD), semua cocok
  termasuk bit jinjing (carry).
- **Bug `JMP ($xxFF)`:** pada NMOS asli, byte tinggi alamat
  tujuan dibaca dari awal halaman yang sama, bukan halaman
  berikutnya. Emulator menirunya persis: penunjuk di `$02FF`
  dengan byte di `$0300` disetel berbeda membuktikan PC
  mendarat memakai byte dari `$0200`.
- **Program utuh:** perkalian 8×8 geser-tambah klasik
  (37 × 19 = 703 = `$02BF`) menutup irisan — bukti rantai
  LSR/BCC/ADC/ROR/DEX/BNE bekerja sebagai program, bukan
  hanya per instruksi.
