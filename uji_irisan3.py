"""Irisan 3: keunikan NMOS — ADC/SBC desimal melawan rujukan
BCD hitungan desimal, bug halaman JMP tidak langsung, dan
program perkalian 8x8 utuh."""
from cpu6502 import CPU

lulus = 0


def cek(kondisi, pesan):
    global lulus
    assert kondisi, pesan
    lulus += 1
    print("  ok:", pesan)


def ke_bcd(n):
    return ((n // 10) << 4) | (n % 10)


def dari_bcd(b):
    return (b >> 4) * 10 + (b & 15)


def jalan(prog, alamat=0x0600):
    cpu = CPU()
    cpu.muat(bytes(prog), alamat)
    cpu.pc = alamat
    cpu.jalankan(maks=100000)
    return cpu


# ADC desimal: SED, LDA #a, CLC/SEC, ADC #b.
def adc_des(a, b, jinjing):
    return jalan([
        0xF8,                    # SED
        0xA9, a,                 # LDA #a
        0x38 if jinjing else 0x18,
        0x69, b,                 # ADC #b
        0x4C, 0x06, 0x06,
    ])


gagal = 0
for a10 in range(0, 100, 7):
    for b10 in range(0, 100, 11):
        for c0 in (0, 1):
            cpu = adc_des(ke_bcd(a10), ke_bcd(b10), c0)
            total = a10 + b10 + c0
            if (cpu.a != ke_bcd(total % 100)
                    or cpu.c != (1 if total >= 100 else 0)):
                gagal += 1
cek(gagal == 0, "ADC desimal: 330 pasangan BCD cocok rujukan")


def sbc_des(a, b, jinjing):
    return jalan([
        0xF8,                    # SED
        0xA9, a,                 # LDA #a
        0x38 if jinjing else 0x18,
        0xE9, b,                 # SBC #b
        0x4C, 0x06, 0x06,
    ])


gagal = 0
for a10 in range(0, 100, 9):
    for b10 in range(0, 100, 13):
        for c0 in (0, 1):
            cpu = sbc_des(ke_bcd(a10), ke_bcd(b10), c0)
            selisih = a10 - b10 - (1 - c0)
            harap = ke_bcd(selisih % 100)
            if (cpu.a != harap
                    or cpu.c != (1 if selisih >= 0 else 0)):
                gagal += 1
cek(gagal == 0, "SBC desimal: pasangan BCD cocok rujukan")

# Bug halaman JMP ($02FF): byte tinggi dibaca dari $0200,
# BUKAN $0300.
cpu = CPU()
cpu.mem[0x02FF] = 0x34
cpu.mem[0x0200] = 0x12        # menurut bug: tinggi dari sini
cpu.mem[0x0300] = 0x99        # perilaku "benar" akan ke sini
cpu.muat(bytes([0x6C, 0xFF, 0x02]), 0x0600)
cpu.pc = 0x0600
cpu.langkah()
cek(cpu.pc == 0x1234, "JMP ($02FF) mendarat di $1234 (bug NMOS)")

# Program utuh: perkalian 8x8 geser-tambah, 37 x 19 = 703.
cpu = CPU()
cpu.mem[0x10] = 37
cpu.mem[0x11] = 19
cpu.muat(bytes([
    0xA9, 0x00,              # LDA #$00
    0x85, 0x13,              # STA $13 (hasil rendah)
    0xA2, 0x08,              # LDX #$08
    0x46, 0x11,              # LSR $11
    0x90, 0x03,              # BCC +3
    0x18,                    # CLC
    0x65, 0x10,              # ADC $10
    0x6A,                    # ROR A
    0x66, 0x13,              # ROR $13
    0xCA,                    # DEX
    0xD0, 0xF3,              # BNE -13
    0x85, 0x12,              # STA $12 (hasil tinggi)
    0x4C, 0x15, 0x06,        # JMP *
]), 0x0600)
cpu.pc = 0x0600
cpu.jalankan(maks=10000)
cek(cpu.mem[0x12] == 0x02 and cpu.mem[0x13] == 0xBF,
    "37 x 19 = 703 = $02BF lewat program geser-tambah")

print(f"IRISAN 3 LULUS: {lulus} cek")
