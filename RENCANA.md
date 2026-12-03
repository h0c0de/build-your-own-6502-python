# Rencana — Build 52: Emulator CPU 6502 (NMOS)

Seri build-your-own-x, build ke-52. Panduan = dokumentasi
opcode MOS 6502 (151 opcode resmi, 13 mode pengalamatan) dan
program uji fungsional Klaus Dormann. Termasuk keunikan NMOS:
bug lompatan halaman JMP tidak langsung, mode desimal (ADC/SBC
BCD), dan bit B pada tumpukan.

## Irisan

1. **Inti CPU** — register, mode pengalamatan, muat/simpan,
   ALU, cabang; uji unit program rakitan tangan.
2. **Uji fungsional Dormann** — citra memori resmi 64 KB
   dijalankan dari $0400; harus berhenti di jebakan sukses
   $3469 (±30,6 juta instruksi).
3. **Keunikan NMOS** — mode desimal terhadap tabel hitungan
   tangan, bug JMP ($xxFF), dan program kecil utuh (perkalian
   + urut gelembung) dengan hasil yang diketahui.

## Pagar selesai

- [x] Irisan 1 lulus uji
- [x] Irisan 2 lulus uji
- [x] Irisan 3 lulus uji
- [x] README + CATATAN lengkap
- [x] Total 16 cek, semua lulus
