"""Open (and on first run import+analyze) a PS-X EXE in Ghidra; usage: gh.py <exe> <script.py> [args]
The script is exec'd with `prog`, `flat`, `decomp(addr)` in scope."""
import os, sys
os.environ.setdefault('GHIDRA_INSTALL_DIR', '/opt/homebrew/Cellar/ghidra/12.1.4/libexec')
import pyghidra
pyghidra.start()
exe = sys.argv[1]
with pyghidra.open_program(exe, project_location='./ghidra', project_name='marie',
                           language='MIPS:LE:32:default', loader='ghidra.app.util.opinion.BinaryLoader', analyze=False) as flat:
    prog = flat.getCurrentProgram()
    _sp = prog.getAddressFactory().getDefaultAddressSpace()
    A = lambda x: _sp.getAddress(x)
    if str(prog.getImageBase()) != '8000f800':
        prog.setImageBase(A(0x8000f800), True)
        import struct
        d = open(exe, 'rb').read()
        pc = struct.unpack_from('<I', d, 0x10)[0]
        from ghidra.app.cmd.disassemble import DisassembleCommand
        flat.addEntryPoint(A(pc)); flat.createFunction(A(pc), 'entry')
        flat.analyzeAll(prog)
    from ghidra.app.decompiler import DecompInterface
    _di = DecompInterface(); _di.openProgram(prog)
    def decomp(addr):
        f = flat.getFunctionContaining(A(addr))
        if f is None: return f'no function at {addr:x}'
        r = _di.decompileFunction(f, 120, None)
        return f'// {f.getName()} @ {f.getEntryPoint()}\n' + (r.getDecompiledFunction().getC() if r.decompileCompleted() else 'FAILED')
    def xrefs(addr):
        return [(str(r.getFromAddress()), str(r.getReferenceType())) for r in flat.getReferencesTo(A(addr))]
    if len(sys.argv) > 2:
        exec(open(sys.argv[2]).read())
