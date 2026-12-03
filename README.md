# Bangun Emulator CPU 6502 Sendiri (Python)

Emulator MOS 6502 varian NMOS dari nol dengan Python murni —
151 opcode resmi, 13 mode pengalamatan, mode desimal (BCD),
dan bug halaman `JMP ($xxFF)` yang asli — dibuktikan dengan
program uji fungsional legendaris Klaus Dormann: **30.646.177
instruksi tanpa satu pun kesalahan**, berhenti persis di
jebakan sukses `$3469`.

Bagian dari seri [build-your-own-x](https://github.com/h0c0de/build-your-own-x)
— build #52. Lihat `CATATAN.md` untuk temuan per irisan dan
`RENCANA.md` untuk pagar penyelesaiannya.

## Isi

- `cpu6502.py` — emulatornya: kelas `CPU` dengan `muat()`,
  `langkah()` (satu instruksi), dan `jalankan()` (sampai PC
  berhenti bergerak / jebakan `JMP *`).
- `uji_irisan1.py` — inti CPU: program rakitan tangan untuk
  muat/simpan, ALU, tumpukan, subrutin, pengalamatan tak
  langsung, dan cabang (10 cek).
- `uji_irisan2.py` — uji fungsional Dormann penuh dari citra
  memori resmi 64 KB mulai `$0400` (2 cek, ±40 detik).
- `uji_irisan3.py` — keunikan NMOS: ADC/SBC desimal melawan
  rujukan hitungan desimal, bug `JMP ($02FF)`, dan program
  perkalian 8×8 utuh (4 cek).

## Cara menjalankan

```bash
python3 uji_irisan1.py
python3 uji_irisan2.py   # butuh ../6502-ref/uji_fungsional.bin
python3 uji_irisan3.py
```

Citra uji Dormann (`6502_functional_test.bin`, citra memori
penuh 65.536 byte, MD5 `9905ef74087a2ffb67b9d632d0acd6b1`)
diambil dari repo Klaus2m5/6502_65C02_functional_tests dan
tidak ikut diterbitkan di repo ini.

## Contoh pakai

```python
from cpu6502 import CPU

cpu = CPU()
cpu.muat(bytes([0xA9, 0x2A, 0x4C, 0x02, 0x06]), 0x0600)  # LDA #$2A; JMP *
cpu.pc = 0x0600
cpu.jalankan()
assert cpu.a == 0x2A
```

## Keputusan lingkup

- **Hanya opcode resmi NMOS.** Opcode tak resmi (LAX, SAX,
  DCP, …) dan tambahan 65C02 tidak dibuat — uji Dormann yang
  dipakai memang hanya menguji perilaku terdokumentasi NMOS.
- **Tanpa hitungan siklus.** Yang dibuktikan adalah kesetiaan
  fungsional (register, flag, memori), bukan ketepatan waktu
  per siklus.
- **Interupsi tidak dimodelkan sebagai peristiwa eksternal.**
  BRK/RTI/PHP/PLP berjalan sesuai semantik instruksinya;
  tidak ada sumber IRQ/NMI dari luar.
