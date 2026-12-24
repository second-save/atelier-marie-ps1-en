import sys, capstone
d = open(sys.argv[1], 'rb').read()
a, n = int(sys.argv[2], 16), int(sys.argv[3], 16)
md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS32 | capstone.CS_MODE_LITTLE_ENDIAN)
off = a - 0x8000f800
for i in md.disasm(d[off:off + n], a): print(f'{i.address:08x} {i.mnemonic} {i.op_str}')
