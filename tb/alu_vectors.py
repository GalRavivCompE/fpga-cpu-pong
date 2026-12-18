"""Generate ALU inputs and expected outputs using the Python ISA model."""

from assembler import assemble
from cpu import CPU

# Order follows the four-bit control codes in rtl/alu_pkg.sv.
operations = "ADD SUB MUL DIV MOD AND OR XOR NOT LSHIFT RSHIFT RSHIFT_SIGN EQ GT UGT".split()
values = (0, 1, 2, 7, 31, 32, 33, 0x7FFFFFFF, 0x80000000, 0xFFFFFFF9, 0xFFFFFFFF)


def reference(op, a, b):
    if op in ("DIV", "MOD") and b == 0:
        return 0, 1
    if op in ("EQ", "GT", "UGT"):
        # A true comparison executes the next instruction at byte PC 4.
        source = f"IF_{op} R1, R2, 1\nHALT\nHALT"
    elif op == "NOT":
        source = "NOT R3, R1"
    else:
        source = f"{op} R3, R1, R2"
    cpu = CPU(assemble(source))
    cpu.write_reg(1, a)
    cpu.write_reg(2, b)
    cpu.step()
    if op in ("EQ", "GT", "UGT"):
        return int(cpu.pc == 4), 0
    return cpu.read_reg(3), 0


if __name__ == "__main__":
    for code, op in enumerate(operations):
        for a in values:
            for b in values:
                result, error = reference(op, a, b)
                print(f"{code:x} {a:08x} {b:08x} {result:08x} {error}")
    print("f 0 0 0 1")  # Reserved operation
