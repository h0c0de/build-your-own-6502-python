"""Irisan 1: inti CPU — program rakitan tangan untuk muat/simpan,
ALU, tumpukan, subrutin, pengalamatan tak langsung, dan cabang."""
from cpu6502 import CPU

lulus = 0


def cek(kondisi, pesan):
    global lulus
    assert kondisi, pesan
    lulus += 1
    print("  ok:", pesan)


def jalan(prog, alamat=0x0600):
    cpu = CPU()
    cpu.muat(bytes(prog), alamat)
    cpu.pc = alamat
    cpu.jalankan(maks=100000)
    return cpu


# A: muat, pindah register, simpan, ADC dengan luapan bertanda.
cpu = jalan([
    0xA9, 0x42,              # LDA #$42
    0xAA,                    # TAX
    0xE8,                    # INX
    0x8D, 0x00, 0x02,        # STA $0200
    0xA9, 0x50,              # LDA #$50
    0x18,                    # CLC
    0x69, 0x50,              # ADC #$50
    0x4C, 0x0C, 0x06,        # JMP *
])
cek(cpu.x == 0x43, "TAX+INX: X = $43")
cek(cpu.mem[0x0200] == 0x42, "STA absolut menyimpan A")
cek(cpu.a == 0xA0 and cpu.v == 1 and cpu.n == 1 and cpu.c == 0,
    "ADC $50+$50 = $A0, V=1 N=1 C=0")

# B: gelung jumlah 1..10 memakai ADC zp + CPX + BNE.
cpu = jalan([
    0xA9, 0x00,              # LDA #0
    0xA2, 0x01,              # LDX #1
    0x86, 0x10,              # STX $10
    0x18,                    # CLC
    0x65, 0x10,              # ADC $10
    0xE8,                    # INX
    0xE0, 0x0B,              # CPX #$0B
    0xD0, 0xF6,              # BNE -10
    0x8D, 0x01, 0x02,        # STA $0201
    0x4C, 0x11, 0x06,        # JMP *
])
cek(cpu.mem[0x0201] == 55, "jumlah 1..10 = 55 di $0201")
cek(cpu.x == 0x0B, "gelung berhenti di X=11")

# C: tumpukan + subrutin.
cpu = jalan([
    0xA9, 0x07,              # LDA #$07
    0x48,                    # PHA
    0xA9, 0x00,              # LDA #$00
    0x68,                    # PLA
    0x20, 0x0C, 0x06,        # JSR $060C
    0x4C, 0x09, 0x06,        # JMP *
    0x18,                    # CLC
    0x69, 0x05,              # ADC #$05
    0x60,                    # RTS
])
cek(cpu.a == 12, "PHA/PLA + JSR: A = 7 + 5 = 12")
cek(cpu.sp == 0xFF, "tumpukan seimbang sesudah RTS")

# D: pengalamatan (zp),Y baca dan tulis.
cpu = jalan([
    0xA9, 0x00, 0x85, 0x20,  # ptr = $0200
    0xA9, 0x02, 0x85, 0x21,
    0xA0, 0x03,              # LDY #$03
    0xA9, 0x77,              # LDA #$77
    0x91, 0x20,              # STA ($20),Y
    0xA9, 0x00,              # LDA #$00
    0xB1, 0x20,              # LDA ($20),Y
    0x4C, 0x12, 0x06,        # JMP *
])
cek(cpu.mem[0x0203] == 0x77 and cpu.a == 0x77,
    "(zp),Y menulis dan membaca $0203")

# E: BIT, CMP, geser akumulator.
cpu = jalan([
    0xA9, 0xC0,              # LDA #$C0
    0x8D, 0x00, 0x02,        # STA $0200
    0xA9, 0x40,              # LDA #$40
    0x2C, 0x00, 0x02,        # BIT $0200 -> N=1 V=1 Z=0
    0x4C, 0x0A, 0x06,
])
cek(cpu.n == 1 and cpu.v == 1 and cpu.z == 0,
    "BIT menyalin bit 7/6 operand ke N/V")
cpu = jalan([
    0xA9, 0x81,              # LDA #$81
    0x0A,                    # ASL A -> $02, C=1
    0x2A,                    # ROL A -> $05, C=0
    0x4A,                    # LSR A -> $02, C=1
    0xC9, 0x02,              # CMP #$02 -> Z=1 C=1
    0x4C, 0x07, 0x06,
])
cek(cpu.a == 0x02 and cpu.z == 1 and cpu.c == 1,
    "ASL/ROL/LSR akumulator + CMP sama")

print(f"IRISAN 1 LULUS: {lulus} cek")
