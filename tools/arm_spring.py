"""Replay the host spring cases under sandboxed ARM emulation."""
from pathlib import Path
import subprocess
import struct
import sys
import unittest

from offline_suite import probe
from spring_config import PYELFTOOLS, REQUIRED_TESTS, UNICORN

probe()
sys.path.insert(0, sys.argv[1])

import elftools
import unicorn
from elftools.elf.elffile import ELFFile
from unicorn import Uc, UcError, UC_ARCH_ARM, UC_MODE_THUMB, UC_PROT_READ, UC_PROT_EXEC, UC_PROT_WRITE
from unicorn.arm_const import (UC_CPU_ARM_CORTEX_A7, UC_ARM_REG_LR, UC_ARM_REG_PC,
                               UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_SP)


if unicorn.__version__ != UNICORN or elftools.__version__ != PYELFTOOLS:
    raise SystemExit("Unexpected ARM dependencies. Run make setup-spring.")

Q = 65536
CODE, STATE, STACK, RETURN = 0x10000, 0x20000, 0x30000, 0x10ffe


def machine(code):
    cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
    cpu.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A7)
    cpu.mem_map(CODE, 4096, UC_PROT_READ | UC_PROT_EXEC)
    cpu.mem_write(CODE, code)
    for page in (STATE, STACK):
        cpu.mem_map(page, 4096, UC_PROT_READ | UC_PROT_WRITE)
    return cpu


def step(cpu, target, dt, hz, damping):
    sp = STACK + 4088
    cpu.reg_write(UC_ARM_REG_R0, STATE)
    cpu.reg_write(UC_ARM_REG_R1, target)
    cpu.reg_write(UC_ARM_REG_R2, dt)
    cpu.reg_write(UC_ARM_REG_R3, hz)
    cpu.reg_write(UC_ARM_REG_SP, sp)
    cpu.mem_write(sp, struct.pack("<i", damping))
    cpu.reg_write(UC_ARM_REG_LR, RETURN | 1)
    cpu.emu_start(CODE | 1, RETURN, count=4096)
    pc = cpu.reg_read(UC_ARM_REG_PC)
    if pc != RETURN:
        raise RuntimeError(f"missing return after 4096 instructions, pc={pc:#x}")
    return cpu.reg_read(UC_ARM_REG_R0), *struct.unpack("<ii", cpu.mem_read(STATE, 8))


def load(version):
    with open(f"ui{version}.o", "rb") as obj:
        elf = ELFFile(obj)
        name = ".text.spring_step"
        index = elf.get_section_index(name)
        if index is None or elf["e_machine"] != "EM_ARM" or not elf.little_endian:
            raise ValueError("missing little-endian ARM spring")
        for section in elf.iter_sections():
            if section["sh_type"] in ("SHT_REL", "SHT_RELA") and section["sh_info"] == index:
                raise ValueError("spring requires relocation")
        code = elf.get_section(index).data()
        if not 0 < len(code) < RETURN - CODE:
            raise ValueError("invalid spring size")
        return code


def host_trace():
    return subprocess.check_output([Path.cwd().parent / "spring", "--trace"],
                                   text=True, timeout=5).splitlines()


def replay(cpu, lines):
    rows = iter(lines)
    frames = 0
    seen = set()
    for header in rows:
        case = tuple(map(int, header.split()))
        start, end, hz, damping, reverse = case
        if case in seen:
            raise ValueError(f"duplicate case {case}")
        seen.add(case)
        distance = abs(end - start)
        margin = distance * Q // 50 if distance <= 86 else 60 * Q
        x, v = start * Q, 0
        cpu.mem_write(STATE, struct.pack("<ii", x, v))
        target = end * Q
        for ms in range(0, 3000, 16):
            where = f"case {case} frame {ms // 16 + 1}"
            if reverse and ms == 64:
                if x in (start * Q, target) or v * (end - start) <= 0:
                    raise ValueError(f"{where}: no outward motion")
                target = start * Q
            previous = x
            expected = tuple(map(int, next(rows, "").split()))
            try:
                actual = step(cpu, target, min(16, 3000 - ms), hz, damping)
            except (UcError, RuntimeError) as error:
                raise ValueError(f"{where}: {error}") from error
            frames += 1
            if actual != expected:
                raise ValueError(f"{where}: host {expected}, ARM {actual}")
            moving, x, v = actual
            if not min(start, end) * Q - margin <= x <= max(start, end) * Q + margin or abs(v) > 32767 * Q:
                raise ValueError(f"{where}: outside bounds")
            if distance <= 86 and abs(x - previous) > distance * Q // 4:
                raise ValueError(f"{where}: snapped")
            if reverse and ms == 64 and v * (end - start) >= 0:
                raise ValueError(f"{where}: failed to reverse")
            if moving == 0:
                if (reverse and ms < 64) or x != target or v:
                    raise ValueError(f"{where}: false rest")
                break
            if moving != 1:
                raise ValueError(f"{where}: invalid moving flag")
        else:
            raise ValueError(f"{case}: still moving after 3000 ms")
    required = {(a, b, hz, damping, reverse)
                for d in (1, 86, 300, 2049, 28000, 32000)
                for a, b in ((0, d), (d, 0))
                for hz, damping in ((300, 95), (360, 82)) if d != 1 or hz == 300
                for reverse in range(2 if d == 28000 else 1)}
    if seen != required:
        raise ValueError("incomplete or unexpected spring matrix")
    return frames


class Controls(unittest.TestCase):
    def test_return(self):
        # movs r0, #1; bx lr
        self.assertEqual(step(machine(b"\x01\x20\x70\x47"), 0, 16, 300, 95), (1, 0, 0))

    def test_trace_mismatch(self):
        trace = host_trace()
        moving, x, v = map(int, trace[1].split())
        trace[1] = f"{moving} {x + 1} {v}"
        with self.assertRaisesRegex(ValueError, "frame 1"):
            replay(machine(load(13)), trace)

    def test_matrix(self):
        code = load(13)
        self.assertEqual(code, load(12))
        frames = replay(machine(code), host_trace())
        print(f"Unicorn {unicorn.__version__} Cortex-A7 Thumb NOVA_FW=13, "
              f"{len(code)} bytes identical to 12, 26 cases, {frames} frames")

    def test_unmapped_read(self):
        # movs r0, #0; ldr r0, [r0]
        with self.assertRaises(UcError) as caught:
            step(machine(b"\x00\x20\x00\x68"), 0, 16, 300, 95)
        self.assertEqual(caught.exception.errno, unicorn.UC_ERR_READ_UNMAPPED)

    def test_runaway(self):
        with self.assertRaisesRegex(RuntimeError, "missing return"):
            step(machine(b"\xfe\xe7"), 0, 16, 300, 95)


result = unittest.main(argv=[sys.argv[0]], exit=False).result
if not result.wasSuccessful() or result.testsRun != REQUIRED_TESTS or result.skipped:
    raise SystemExit(f"ARM spring verification requires {REQUIRED_TESTS} passing tests without skips")
