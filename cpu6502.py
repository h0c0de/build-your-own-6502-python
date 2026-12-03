"""Emulator CPU MOS 6502 (NMOS, opcode resmi saja) — build 52
seri build-your-own-x.

151 opcode resmi dalam 56 mnemonik dan 13 mode pengalamatan,
termasuk keunikan NMOS yang diuji program fungsional Dormann:
  * JMP tidak langsung membaca alamat lompat dari halaman yang
    sama bila byte rendahnya $FF (bug halaman asli);
  * ADC/SBC desimal (BCD) dengan flag ala NMOS;
  * bit B hanya ada pada salinan status yang didorong ke
    tumpukan, tidak pernah di register itu sendiri.

API: CPU().muat(data, alamat), .langkah() satu instruksi,
.jalankan(maks) sampai jebakan (PC diam) atau batas langkah.
"""

__all__ = ["CPU", "GalatCPU"]


class GalatCPU(ValueError):
    """Opcode tidak resmi / tidak dikenal."""


# Mode pengalamatan
IMP, ACC, IMM, ZP, ZPX, ZPY, ABS, ABX, ABY, IND, IDX, IDY, REL = range(13)
_PANJANG = {IMP: 1, ACC: 1, IMM: 2, ZP: 2, ZPX: 2, ZPY: 2, ABS: 3,
            ABX: 3, ABY: 3, IND: 3, IDX: 2, IDY: 2, REL: 2}


def _bangun_tabel():
    """opcode -> (nama, mode) untuk 151 opcode resmi."""
    t = {}
    konstan = dict(imp=IMP, acc=ACC, imm=IMM, zp=ZP, zpx=ZPX,
                   zpy=ZPY, abs=ABS, abx=ABX, aby=ABY, ind=IND,
                   idx=IDX, idy=IDY, rel=REL)

    def isi(nama, **mode_op):
        for mode, op in mode_op.items():
            t[op] = (nama, konstan[mode])
    for nama, dasar in (("ADC", 0x61), ("AND", 0x21), ("CMP", 0xC1),
                        ("EOR", 0x41), ("LDA", 0xA1), ("ORA", 0x01),
                        ("SBC", 0xE1), ("STA", 0x81)):
        ops = {}
        for mode, geser in (("idx", 0), ("zp", 4), ("imm", 8),
                            ("abs", 12), ("idy", 16), ("zpx", 20),
                            ("aby", 24), ("abx", 28)):
            if nama == "STA" and mode == "imm":
                continue
            ops[mode] = dasar + geser
        isi(nama, **ops)
    isi("ASL", acc=0x0A, zp=0x06, zpx=0x16, abs=0x0E, abx=0x1E)
    isi("LSR", acc=0x4A, zp=0x46, zpx=0x56, abs=0x4E, abx=0x5E)
    isi("ROL", acc=0x2A, zp=0x26, zpx=0x36, abs=0x2E, abx=0x3E)
    isi("ROR", acc=0x6A, zp=0x66, zpx=0x76, abs=0x6E, abx=0x7E)
    isi("BIT", zp=0x24, abs=0x2C)
    isi("CPX", imm=0xE0, zp=0xE4, abs=0xEC)
    isi("CPY", imm=0xC0, zp=0xC4, abs=0xCC)
    isi("DEC", zp=0xC6, zpx=0xD6, abs=0xCE, abx=0xDE)
    isi("INC", zp=0xE6, zpx=0xF6, abs=0xEE, abx=0xFE)
    isi("JMP", abs=0x4C, ind=0x6C)
    isi("LDX", imm=0xA2, zp=0xA6, zpy=0xB6, abs=0xAE, aby=0xBE)
    isi("LDY", imm=0xA0, zp=0xA4, zpx=0xB4, abs=0xAC, abx=0xBC)
    isi("STX", zp=0x86, zpy=0x96, abs=0x8E)
    isi("STY", zp=0x84, zpx=0x94, abs=0x8C)
    for nama, op in (("BCC", 0x90), ("BCS", 0xB0), ("BEQ", 0xF0),
                     ("BMI", 0x30), ("BNE", 0xD0), ("BPL", 0x10),
                     ("BVC", 0x50), ("BVS", 0x70)):
        isi(nama, rel=op)
    for nama, op in (("BRK", 0x00), ("JSR", 0x20), ("RTI", 0x40),
                     ("RTS", 0x60), ("PHA", 0x48), ("PHP", 0x08),
                     ("PLA", 0x68), ("PLP", 0x28), ("TAX", 0xAA),
                     ("TAY", 0xA8), ("TXA", 0x8A), ("TYA", 0x98),
                     ("TSX", 0xBA), ("TXS", 0x9A), ("DEX", 0xCA),
                     ("DEY", 0x88), ("INX", 0xE8), ("INY", 0xC8),
                     ("CLC", 0x18), ("SEC", 0x38), ("CLI", 0x58),
                     ("SEI", 0x78), ("CLD", 0xD8), ("SED", 0xF8),
                     ("CLV", 0xB8), ("NOP", 0xEA)):
        isi(nama, imp=op)
    return t


_TABEL = _bangun_tabel()


class CPU:
    def __init__(self):
        self.mem = bytearray(65536)
        self.a = self.x = self.y = 0
        self.sp = 0xFF
        self.pc = 0
        self.n = self.v = self.d = self.i = self.z = self.c = 0
        self.jumlah = 0

    # -- utilitas -------------------------------------------------
    def muat(self, data, alamat=0):
        self.mem[alamat:alamat + len(data)] = data
        return self

    def status(self, dari_tumpukan=False):
        """Byte status; bit B hanya pada salinan tumpukan (dan
        bit 5 selalu 1 di sana maupun dari PLP diabaikan)."""
        p = (self.n << 7 | self.v << 6 | self.d << 3 | self.i << 2
             | self.z << 1 | self.c)
        if dari_tumpukan:
            p |= 0x30
        return p

    def _pasang_status(self, p):
        self.n = (p >> 7) & 1
        self.v = (p >> 6) & 1
        self.d = (p >> 3) & 1
        self.i = (p >> 2) & 1
        self.z = (p >> 1) & 1
        self.c = p & 1

    def _nz(self, nilai):
        self.n = 1 if nilai & 0x80 else 0
        self.z = 1 if nilai == 0 else 0

    def _dorong(self, nilai):
        self.mem[0x100 + self.sp] = nilai
        self.sp = (self.sp - 1) & 0xFF

    def _tarik(self):
        self.sp = (self.sp + 1) & 0xFF
        return self.mem[0x100 + self.sp]

    def _baca16(self, alamat):
        return self.mem[alamat] | (self.mem[(alamat + 1) & 0xFFFF]
                                   << 8)

    # -- pengalamatan ---------------------------------------------
    def _alamat(self, mode):
        mem, pc = self.mem, self.pc
        if mode == IMM:
            return pc + 1
        if mode == ZP:
            return mem[pc + 1]
        if mode == ZPX:
            return (mem[pc + 1] + self.x) & 0xFF
        if mode == ZPY:
            return (mem[pc + 1] + self.y) & 0xFF
        if mode == ABS:
            return self._baca16(pc + 1)
        if mode == ABX:
            return (self._baca16(pc + 1) + self.x) & 0xFFFF
        if mode == ABY:
            return (self._baca16(pc + 1) + self.y) & 0xFFFF
        if mode == IDX:
            zp = (mem[pc + 1] + self.x) & 0xFF
            return mem[zp] | (mem[(zp + 1) & 0xFF] << 8)
        if mode == IDY:
            zp = mem[pc + 1]
            dasar = mem[zp] | (mem[(zp + 1) & 0xFF] << 8)
            return (dasar + self.y) & 0xFFFF
        raise GalatCPU(f"mode tanpa alamat: {mode}")

    # -- operasi ---------------------------------------------------
    def _adc(self, m):
        a = self.a
        if self.d:
            bin_ = a + m + self.c
            al = (a & 15) + (m & 15) + self.c
            if al >= 10:
                al = ((al + 6) & 15) + 16
            ah = (a >> 4) + (m >> 4) + (al >> 4)
            self.v = 1 if (a ^ bin_) & (m ^ bin_) & 0x80 else 0
            self.n = 1 if bin_ & 0x80 else 0
            self.z = 1 if (bin_ & 0xFF) == 0 else 0
            if ah >= 10:
                ah += 6
            self.c = 1 if ah > 15 else 0
            self.a = ((ah << 4) | (al & 15)) & 0xFF
        else:
            r = a + m + self.c
            self.v = 1 if (a ^ r) & (m ^ r) & 0x80 else 0
            self.c = 1 if r > 0xFF else 0
            self.a = r & 0xFF
            self._nz(self.a)

    def _sbc(self, m):
        a = self.a
        if self.d:
            bin_ = a - m - (1 - self.c)
            al = (a & 15) - (m & 15) - (1 - self.c)
            ah = (a >> 4) - (m >> 4)
            if al < 0:
                al -= 6
                ah -= 1
            if ah < 0:
                ah -= 6
            self.v = 1 if (a ^ bin_) & (a ^ m) & 0x80 else 0
            self.n = 1 if bin_ & 0x80 else 0
            self.z = 1 if (bin_ & 0xFF) == 0 else 0
            self.c = 1 if bin_ >= 0 else 0
            self.a = ((ah << 4) | (al & 15)) & 0xFF
        else:
            self._adc(m ^ 0xFF)

    def _banding(self, reg, m):
        r = (reg - m) & 0x1FF
        self.c = 1 if reg >= m else 0
        self._nz(r & 0xFF)

    def _geser(self, nama, nilai):
        if nama == "ASL":
            self.c = (nilai >> 7) & 1
            nilai = (nilai << 1) & 0xFF
        elif nama == "LSR":
            self.c = nilai & 1
            nilai >>= 1
        elif nama == "ROL":
            c_baru = (nilai >> 7) & 1
            nilai = ((nilai << 1) | self.c) & 0xFF
            self.c = c_baru
        else:  # ROR
            c_baru = nilai & 1
            nilai = (nilai >> 1) | (self.c << 7)
            self.c = c_baru
        self._nz(nilai)
        return nilai

    # -- langkah ----------------------------------------------------
    def langkah(self):
        mem = self.mem
        pc = self.pc
        op = mem[pc]
        entri = _TABEL.get(op)
        if entri is None:
            raise GalatCPU(f"opcode tidak resmi ${op:02X} di ${pc:04X}")
        nama, mode = entri
        self.jumlah += 1
        berikut = pc + _PANJANG[mode]

        if mode in (IMM, ZP, ZPX, ZPY, ABS, ABX, ABY, IDX, IDY):
            alamat = self._alamat(mode)
            nilai = mem[alamat]
        else:
            alamat = nilai = None

        if nama == "LDA":
            self.a = nilai
            self._nz(nilai)
        elif nama == "LDX":
            self.x = nilai
            self._nz(nilai)
        elif nama == "LDY":
            self.y = nilai
            self._nz(nilai)
        elif nama == "STA":
            mem[alamat] = self.a
        elif nama == "STX":
            mem[alamat] = self.x
        elif nama == "STY":
            mem[alamat] = self.y
        elif nama == "ADC":
            self._adc(nilai)
        elif nama == "SBC":
            self._sbc(nilai)
        elif nama == "AND":
            self.a &= nilai
            self._nz(self.a)
        elif nama == "ORA":
            self.a |= nilai
            self._nz(self.a)
        elif nama == "EOR":
            self.a ^= nilai
            self._nz(self.a)
        elif nama == "CMP":
            self._banding(self.a, nilai)
        elif nama == "CPX":
            self._banding(self.x, nilai)
        elif nama == "CPY":
            self._banding(self.y, nilai)
        elif nama == "BIT":
            self.z = 1 if (self.a & nilai) == 0 else 0
            self.n = (nilai >> 7) & 1
            self.v = (nilai >> 6) & 1
        elif nama in ("ASL", "LSR", "ROL", "ROR"):
            if mode == ACC:
                self.a = self._geser(nama, self.a)
            else:
                mem[alamat] = self._geser(nama, nilai)
        elif nama == "INC":
            mem[alamat] = (nilai + 1) & 0xFF
            self._nz(mem[alamat])
        elif nama == "DEC":
            mem[alamat] = (nilai - 1) & 0xFF
            self._nz(mem[alamat])
        elif nama == "JMP":
            if mode == ABS:
                berikut = alamat
            else:  # IND dengan bug halaman NMOS
                ptr = self._baca16(pc + 1)
                rendah = mem[ptr]
                tinggi = mem[(ptr & 0xFF00)
                             | ((ptr + 1) & 0xFF)]
                berikut = rendah | (tinggi << 8)
        elif nama in ("BCC", "BCS", "BEQ", "BMI", "BNE", "BPL",
                      "BVC", "BVS"):
            ambil = {"BCC": not self.c, "BCS": self.c,
                     "BEQ": self.z, "BMI": self.n,
                     "BNE": not self.z, "BPL": not self.n,
                     "BVC": not self.v, "BVS": self.v}[nama]
            if ambil:
                geser = mem[pc + 1]
                if geser >= 0x80:
                    geser -= 0x100
                berikut = (berikut + geser) & 0xFFFF
        elif nama == "JSR":
            kembali = (pc + 2) & 0xFFFF
            self._dorong(kembali >> 8)
            self._dorong(kembali & 0xFF)
            berikut = self._baca16(pc + 1)
        elif nama == "RTS":
            rendah = self._tarik()
            tinggi = self._tarik()
            berikut = ((rendah | (tinggi << 8)) + 1) & 0xFFFF
        elif nama == "BRK":
            kembali = (pc + 2) & 0xFFFF
            self._dorong(kembali >> 8)
            self._dorong(kembali & 0xFF)
            self._dorong(self.status(dari_tumpukan=True))
            self.i = 1
            berikut = self._baca16(0xFFFE)
        elif nama == "RTI":
            self._pasang_status(self._tarik())
            rendah = self._tarik()
            tinggi = self._tarik()
            berikut = rendah | (tinggi << 8)
        elif nama == "PHA":
            self._dorong(self.a)
        elif nama == "PHP":
            self._dorong(self.status(dari_tumpukan=True))
        elif nama == "PLA":
            self.a = self._tarik()
            self._nz(self.a)
        elif nama == "PLP":
            self._pasang_status(self._tarik())
        elif nama == "TAX":
            self.x = self.a
            self._nz(self.x)
        elif nama == "TAY":
            self.y = self.a
            self._nz(self.y)
        elif nama == "TXA":
            self.a = self.x
            self._nz(self.a)
        elif nama == "TYA":
            self.a = self.y
            self._nz(self.a)
        elif nama == "TSX":
            self.x = self.sp
            self._nz(self.x)
        elif nama == "TXS":
            self.sp = self.x
        elif nama == "INX":
            self.x = (self.x + 1) & 0xFF
            self._nz(self.x)
        elif nama == "INY":
            self.y = (self.y + 1) & 0xFF
            self._nz(self.y)
        elif nama == "DEX":
            self.x = (self.x - 1) & 0xFF
            self._nz(self.x)
        elif nama == "DEY":
            self.y = (self.y - 1) & 0xFF
            self._nz(self.y)
        elif nama == "CLC":
            self.c = 0
        elif nama == "SEC":
            self.c = 1
        elif nama == "CLI":
            self.i = 0
        elif nama == "SEI":
            self.i = 1
        elif nama == "CLD":
            self.d = 0
        elif nama == "SED":
            self.d = 1
        elif nama == "CLV":
            self.v = 0
        elif nama == "NOP":
            pass
        self.pc = berikut
        return self

    def jalankan(self, maks=200_000_000):
        """Jalankan sampai PC berhenti berubah (jebakan JMP *)
        atau batas langkah; kembalikan PC akhir."""
        sebelumnya = -1
        while self.jumlah < maks and self.pc != sebelumnya:
            sebelumnya = self.pc
            self.langkah()
        return self.pc
