# Running an ISA program in Python

**Status: all 30 candidate instructions are supported in the Python simulator and assembler.** The list example exercises RAM and counted control flow. Hardware verification is a separate milestone.

Run from the repository root:

```sh
python3 simulator/list_sum.py
python3 -m unittest discover -s simulator -v
```

The [assembly program](../../simulator/list_sum.asm) sums a length-prefixed list. The Python demo loads `[7, 12, 5]` into simulated data RAM: address 256 holds length 3, and addresses 260, 264, and 268 hold the values. The CPU executes `READ` and `ADD` inside a loop and halts with 24 in R1. The tests also run empty and one-item lists and check 32-bit overflow.

The demo's `write_word()` calls **set up RAM before execution**. They are analogous to loading initialized data, not instructions executed by the CPU. The `WRITE` instruction is implemented separately and tested with a small program. The simulated RAM is a 1,024-byte Python `bytearray`; this size and address range are provisional simulator choices, not a board memory map.

## How the pieces fit

1. [`assembler.py`](../../simulator/assembler.py) reads the assembly text. Its first pass records label positions; its second pass converts instructions into 32-bit words. For `GHOST done`, it calculates how many following instructions to skip. For `REPEAT loop`, it calculates how many instructions to move backward.
2. [`list_sum.py`](../../simulator/list_sum.py) loads data into RAM and gives the assembled program to `CPU`.
3. [`cpu.py`](../../simulator/cpu.py) fetches an instruction using the byte PC, decodes fields, and performs one operation. Data RAM is separate from program memory. Word accesses use aligned byte addresses; `READ_BYTE` can use any valid byte address.
4. [`test_list_sum.py`](../../simulator/test_list_sum.py) checks the loop, wraparound, byte order, and an invalid word address.

Only Python's standard library is used: `pathlib.Path` reads the `.asm` file, and `unittest` runs tests. `bytearray`, `int.from_bytes()`, and `int.to_bytes()` are built into Python. The assembler imports no library. `from cpu import CPU` and `from assembler import assemble` import our own neighboring files.

## Run your own program

Save assembly in a file such as `my_program.asm` and run this from the repo root.

```sh
PYTHONPATH=simulator python3 - <<'PY'
from pathlib import Path
from assembler import assemble
from cpu import CPU

cpu = CPU(assemble(Path("my_program.asm").read_text()))
cpu.run()
print("FAIL" if cpu.failed else "HALT")
print("R1 =", cpu.read_reg(1))
PY
```

Use `cpu.write_word(address, value)` before `run()` if the program needs starting data. The model uses RAM only. Peripheral addresses will depend on the hardware design.

`HALT` and `FAIL` both stop at their own PC. `FAIL` returns normally with `cpu.failed` set. An ISA fault stops execution, records the message in `cpu.fault`, and raises an exception. Reaching the Python step limit also raises an exception, with the CPU state left available for inspection or continued stepping.

The HDL CPU can later run the same encoded words and compare its results against this Python model.
