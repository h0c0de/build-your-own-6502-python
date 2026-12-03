"""Irisan 2: uji fungsional 6502 Klaus Dormann — citra resmi
64 KB dari $0400; lulus = berhenti di jebakan sukses $3469."""
import os

from cpu6502 import CPU

lulus = 0


def cek(kondisi, pesan):
    global lulus
    assert kondisi, pesan
    lulus += 1
    print("  ok:", pesan)


berkas = os.path.join(os.path.dirname(__file__), "..",
                      "6502-ref", "uji_fungsional.bin")
cpu = CPU()
cpu.muat(open(berkas, "rb").read(), 0)
cpu.pc = 0x0400
akhir = cpu.jalankan(maks=100_000_000)
cek(akhir == 0x3469,
    f"jebakan sukses $3469 tercapai (PC akhir ${akhir:04X})")
cek(cpu.jumlah > 20_000_000,
    f"instruksi dijalankan: {cpu.jumlah:,}")

print(f"IRISAN 2 LULUS: {lulus} cek")
