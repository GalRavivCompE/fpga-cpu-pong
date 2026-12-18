"""Small two-pass assembler for the candidate ISA.

Pass 1 records label addresses. Pass 2 encodes instructions and converts
GHOST/REPEAT label targets to instruction counts.
"""

OPCODES = {
    "SET_LOW": 0x01, "SET_HIGH": 0x02, "DUPE": 0x03, "ADD": 0x04,
    "SUB": 0x05, "MUL": 0x06, "DIV": 0x07, "MOD": 0x08, "ADD_CONST": 0x09,
    "AND": 0x10, "OR": 0x11, "XOR": 0x12, "NOT": 0x13,
    "LSHIFT": 0x14, "RSHIFT": 0x15, "RSHIFT_SIGN": 0x16,
    "READ": 0x20, "READ_BYTE": 0x21, "WRITE": 0x22,
    "IF_EQ": 0x28, "IF_NE": 0x29, "IF_GT": 0x2A, "IF_UGT": 0x2B,
    "GHOST": 0x30, "REPEAT": 0x31, "LEAP": 0x32, "CALL": 0x33,
    "COUNT": 0x34, "HALT": 0x35, "FAIL": 0x36,
}

THREE_REGISTERS = ("ADD", "SUB", "MUL", "DIV", "MOD", "AND", "OR", "XOR",
                   "LSHIFT", "RSHIFT", "RSHIFT_SIGN")
TWO_REGISTERS = ("DUPE", "NOT", "CALL")
ONE_REGISTER = ("LEAP", "COUNT")
CONDITIONS = ("IF_EQ", "IF_NE", "IF_GT", "IF_UGT")
OPERAND_COUNTS = {
    "SET_LOW": 2, "SET_HIGH": 2, "ADD_CONST": 3,
    "READ": 2, "READ_BYTE": 2, "WRITE": 2,
    "GHOST": 1, "REPEAT": 1, "HALT": 0, "FAIL": 0,
}
OPERAND_COUNTS.update(dict.fromkeys(THREE_REGISTERS + CONDITIONS, 3))
OPERAND_COUNTS.update(dict.fromkeys(TWO_REGISTERS, 2))
OPERAND_COUNTS.update(dict.fromkeys(ONE_REGISTER, 1))


def _register(token):
    if not token.startswith("R") or not token[1:].isdecimal():
        raise ValueError(f"expected register R0–R31, got {token!r}")
    number = int(token[1:])
    if not 0 <= number <= 31:
        raise ValueError(f"register out of range: {token}")
    return number


def _address_register(token):
    if not (token.startswith("[") and token.endswith("]")):
        raise ValueError(f"expected [R0]–[R31], got {token!r}")
    return _register(token[1:-1])


def _number(token, minimum, maximum):
    value = int(token, 0)
    if not minimum <= value <= maximum:
        raise ValueError(f"value {value} outside {minimum}..{maximum}")
    return value


def assemble(source):
    """Convert readable assembly text to a list of 32-bit instruction words."""
    labels = {}
    instructions = []

    # Labels consume no instruction word, so the address is 4 * current count.
    for line_number, raw in enumerate(source.splitlines(), 1):
        line = raw.split(";", 1)[0].strip()
        if not line:
            continue
        if line.endswith(":"):
            label = line[:-1]
            if not label.isidentifier() or label in labels:
                raise ValueError(f"line {line_number}: invalid or duplicate label {label!r}")
            labels[label] = len(instructions)
        else:
            instructions.append((line_number, line))

    words = []
    for index, (line_number, line) in enumerate(instructions):
        try:
            parts = line.split(None, 1)
            mnemonic = parts[0]
            operand_text = parts[1] if len(parts) == 2 else ""
            operands = ([part.strip() for part in operand_text.split(",")]
                        if operand_text else [])
            if mnemonic not in OPCODES:
                raise ValueError(f"unsupported instruction {mnemonic!r}")
            expected = OPERAND_COUNTS[mnemonic]
            if len(operands) != expected:
                raise ValueError(f"{mnemonic} needs {expected} operand(s)")

            word = OPCODES[mnemonic] << 26
            if mnemonic in ("SET_LOW", "SET_HIGH"):
                # The old destination supplies the half we keep.
                dst = _register(operands[0])
                word |= (dst << 21) | (dst << 16)
                word |= _number(operands[1], 0, 65535)
            elif mnemonic in THREE_REGISTERS:
                word |= _register(operands[0]) << 21
                word |= _register(operands[1]) << 16
                word |= _register(operands[2]) << 11
            elif mnemonic == "ADD_CONST":
                word |= _register(operands[0]) << 21
                word |= _register(operands[1]) << 16
                word |= _number(operands[2], -32768, 32767) & 0xFFFF
            elif mnemonic in ("READ", "READ_BYTE", "WRITE"):
                word |= _address_register(operands[1]) << 16
                data_shift = 11 if mnemonic == "WRITE" else 21
                word |= _register(operands[0]) << data_shift
            elif mnemonic == "CALL":
                word |= _register(operands[0]) << 16  # target
                word |= _register(operands[1]) << 21  # link
            elif mnemonic in TWO_REGISTERS:
                word |= _register(operands[0]) << 21
                word |= _register(operands[1]) << 16
            elif mnemonic in ONE_REGISTER:
                shift = 16 if mnemonic == "LEAP" else 21
                word |= _register(operands[0]) << shift
            elif mnemonic in CONDITIONS:
                word |= _register(operands[0]) << 16
                word |= _register(operands[1]) << 11
                # The five high count bits occupy the unused DR field.
                count = _number(operands[2], 0, 65535)
                word |= ((count >> 11) << 21) | (count & 0x7FF)
            elif mnemonic in ("GHOST", "REPEAT"):
                target = operands[0]
                if target in labels:
                    count = (labels[target] - index - 1 if mnemonic == "GHOST"
                             else index - labels[target])
                else:
                    count = _number(target, 0, 65535)
                if count < 0 or (mnemonic == "REPEAT" and count == 0):
                    raise ValueError(f"{mnemonic} target has wrong direction")
                word |= _number(str(count), 0, 65535)
            words.append(word)
        except ValueError as error:
            raise ValueError(f"line {line_number}: {error}") from error
    return words
