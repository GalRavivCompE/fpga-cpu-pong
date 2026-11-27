"""Instruction level Python model of the candidate 32-bit ISA."""

MASK32 = 0xFFFF_FFFF

SET_LOW = 0x01
SET_HIGH = 0x02
DUPE = 0x03
ADD = 0x04
SUB = 0x05
MUL = 0x06
DIV = 0x07
MOD = 0x08
ADD_CONST = 0x09
AND = 0x10
OR = 0x11
XOR = 0x12
NOT = 0x13
LSHIFT = 0x14
RSHIFT = 0x15
RSHIFT_SIGN = 0x16
READ = 0x20
READ_BYTE = 0x21
WRITE = 0x22
IF_EQ = 0x28
IF_NE = 0x29
IF_GT = 0x2A
IF_UGT = 0x2B
GHOST = 0x30
REPEAT = 0x31
LEAP = 0x32
CALL = 0x33
COUNT = 0x34
HALT = 0x35
FAIL = 0x36


def signed32(value):
    """Interpret a 32-bit bit pattern as a signed integer."""
    return value if value < 0x8000_0000 else value - 0x1_0000_0000


def binary_result(opcode, left, right):
    if opcode == ADD:
        return left + right
    if opcode == SUB:
        return left - right
    if opcode == MUL:
        return left * right
    if opcode in (DIV, MOD):
        if right == 0:
            raise ValueError("division by zero")
        left, right = signed32(left), signed32(right)
        # Floor division of magnitudes gives truncation toward zero after
        # restoring the sign. Python's signed // and % use a different rule.
        quotient = abs(left) // abs(right)
        if (left < 0) != (right < 0):
            quotient = -quotient
        return quotient if opcode == DIV else left - quotient * right
    if opcode == AND:
        return left & right
    if opcode == OR:
        return left | right
    if opcode == XOR:
        return left ^ right
    # Clamping the distance gives the specified fill for any count >= 32.
    distance = min(right, 32)
    if opcode == LSHIFT:
        return left << distance
    if opcode == RSHIFT:
        return left >> distance
    return signed32(left) >> distance  # RSHIFT_SIGN


class CPU:
    def __init__(self, program, ram_size=1024):
        self.program = list(program)
        self.regs = [0] * 32
        self.pc = 0  # Byte address in instruction memory.
        self.halted = False
        self.failed = False
        self.fault = None
        # A small simulator-only data RAM. The board memory map is still open.
        self.ram = bytearray(ram_size)

    def read_reg(self, number):
        # R0 is wired to zero, regardless of attempted writes.
        return 0 if number == 0 else self.regs[number]

    def write_reg(self, number, value):
        if number != 0:
            self.regs[number] = value & MASK32

    def _check_address(self, address, size):
        if size == 4 and address % 4:
            raise ValueError(f"unaligned word address {address}")
        if not 0 <= address <= len(self.ram) - size:
            raise ValueError(f"unmapped data address {address}")

    def read_word(self, address):
        self._check_address(address, 4)
        return int.from_bytes(self.ram[address:address + 4], "little")

    def write_word(self, address, value):
        self._check_address(address, 4)
        self.ram[address:address + 4] = (value & MASK32).to_bytes(4, "little")

    def read_byte(self, address):
        self._check_address(address, 1)
        return self.ram[address]

    def step(self):
        """Fetch, decode, and execute one instruction at the current PC."""
        if self.halted:
            raise RuntimeError("CPU is halted")
        try:
            self._execute()
        except (ValueError, RuntimeError) as error:
            self.fault = str(error)
            self.halted = True
            raise

    def _check_program_address(self, address):
        if address % 4 or not 0 <= address // 4 < len(self.program):
            raise RuntimeError(f"invalid instruction address {address}")

    def _execute(self):
        self._check_program_address(self.pc)

        word = self.program[self.pc // 4]
        if not 0 <= word <= MASK32:
            raise ValueError(f"instruction is not 32 bits: {word}")

        opcode = (word >> 26) & 0x3F
        first = (word >> 21) & 0x1F
        second = (word >> 16) & 0x1F
        third = (word >> 11) & 0x1F
        imm16 = word & 0xFFFF
        next_pc = self.pc + 4

        if opcode in (DUPE, NOT):
            if imm16 != 0:
                raise ValueError("DUPE/NOT has nonzero reserved bits")
            value = self.read_reg(second)
            self.write_reg(first, value if opcode == DUPE else ~value)
        elif opcode == SET_LOW:
            if second != 0:
                raise ValueError("SET_LOW has nonzero reserved bits")
            old = self.read_reg(first)
            self.write_reg(first, (old & 0xFFFF_0000) | imm16)
        elif opcode == SET_HIGH:
            if second != 0:
                raise ValueError("SET_HIGH has nonzero reserved bits")
            old = self.read_reg(first)
            self.write_reg(first, (imm16 << 16) | (old & 0xFFFF))
        elif opcode in (ADD, SUB, MUL, DIV, MOD, AND, OR, XOR,
                        LSHIFT, RSHIFT, RSHIFT_SIGN):
            if word & 0x7FF:
                raise ValueError("binary operation has nonzero reserved bits")
            result = binary_result(opcode, self.read_reg(second), self.read_reg(third))
            self.write_reg(first, result)
        elif opcode == ADD_CONST:
            # The embedded 16-bit value is signed; e.g. 0xFFFF means -1.
            signed_imm = imm16 if imm16 < 0x8000 else imm16 - 0x10000
            self.write_reg(first, self.read_reg(second) + signed_imm)
        elif opcode == READ:
            if imm16 != 0:
                raise ValueError("READ has nonzero reserved bits")
            self.write_reg(first, self.read_word(self.read_reg(second)))
        elif opcode == READ_BYTE:
            if imm16 != 0:
                raise ValueError("READ_BYTE has nonzero reserved bits")
            self.write_reg(first, self.read_byte(self.read_reg(second)))
        elif opcode == WRITE:
            if imm16 != 0:
                raise ValueError("WRITE has nonzero reserved bits")
            self.write_word(self.read_reg(second), self.read_reg(first))
        elif opcode in (IF_EQ, IF_NE, IF_GT, IF_UGT):
            left, right = self.read_reg(first), self.read_reg(second)
            if opcode == IF_EQ:
                condition = left == right
            elif opcode == IF_NE:
                condition = left != right
            elif opcode == IF_GT:
                condition = signed32(left) > signed32(right)
            else:
                condition = left > right
            if not condition and imm16:
                next_pc += 4 * imm16
                self._check_program_address(next_pc)
        elif opcode == GHOST:
            if (word >> 16) & 0x3FF:
                raise ValueError("GHOST has nonzero reserved bits")
            next_pc += 4 * imm16
            if imm16:
                self._check_program_address(next_pc)
        elif opcode == REPEAT:
            if (word >> 16) & 0x3FF:
                raise ValueError("REPEAT has nonzero reserved bits")
            if imm16 == 0:
                raise ValueError("REPEAT count must be at least one")
            next_pc = self.pc - 4 * imm16
            self._check_program_address(next_pc)
        elif opcode in (LEAP, COUNT):
            if word & 0x1F_FFFF:
                raise ValueError("LEAP/COUNT has nonzero reserved bits")
            if opcode == LEAP:
                next_pc = self.read_reg(first)
                self._check_program_address(next_pc)
            else:
                self.write_reg(first, self.pc)
        elif opcode == CALL:
            if imm16 != 0:
                raise ValueError("CALL has nonzero reserved bits")
            target = self.read_reg(first)
            self._check_program_address(target)
            self.write_reg(second, next_pc)
            next_pc = target
        elif opcode in (HALT, FAIL):
            if word & 0x03FF_FFFF:
                raise ValueError("HALT/FAIL has nonzero reserved bits")
            self.failed = opcode == FAIL
            self.halted = True
            return
        else:
            raise ValueError(f"invalid opcode 0x{opcode:02X}")

        self.pc = next_pc

    def run(self, max_steps=1000):
        """Run until HALT or FAIL, or raise on a fault or step limit."""
        for _ in range(max_steps):
            if self.halted:
                return
            self.step()
        if not self.halted:
            raise RuntimeError(f"program did not halt within {max_steps} steps")
