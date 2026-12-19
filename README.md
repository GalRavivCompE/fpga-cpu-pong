# Custom 32-bit ISA and CPU Simulator

I designed a 32-bit instruction set architecture (ISA) to learn how a CPU executes software, from the bits that encode an instruction to the register or memory location it changes. The Python assembler and simulator support 30 instructions. [Rotate left](docs/isa/reference.md#rol) is planned. My hardware goal is to run a game such as Pong on an FPGA, with the game logic written in my assembly language.

## Run the list-sum demo

From the repository root, run these commands with Python 3. Both use only the standard library.

```sh
python3 simulator/list_sum.py
python3 -m unittest discover -s simulator -v
```

The demo loads a list length and three values into simulated RAM, then executes the [assembly program](simulator/list_sum.asm). The program reads one word at a time, accumulates the sum in register R1, and halts. Its output is:

```text
List: [7, 12, 5]
Sum in R1: 24
Stopped at byte PC: 44
```

## How the design works

- **Instruction encoding.** Each 32-bit instruction has a 6-bit opcode. Five-bit register fields select among 32 registers. R0 always reads as zero. [ISA reference](docs/isa/reference.md)
- **Control flow.** A conditional can skip a fixed number of instructions. In the list loop, `IF_EQ R3, R0, 1` lets the following `GHOST done` execute when the remaining count reaches zero. Otherwise the CPU skips the jump and processes another item. [Loop walkthrough](docs/simulation/list-sum.md)
- **Assembly and execution.** The assembler records labels on its first pass and encodes instructions on its second. The simulator fetches those words using a byte-addressed program counter and provides a separate byte-addressed data RAM. [Assembler](simulator/assembler.py) · [Simulator](simulator/cpu.py)

The automated tests exercise cases including empty lists, arithmetic wraparound, signed division, byte order, and a function call that uses the same register for its target and return address. [Instruction tests](simulator/test_full_isa.py) · [Memory and list tests](simulator/test_list_sum.py)

## SystemVerilog register file

The [register file](rtl/register_file.sv) has two synchronous read ports and one write port. R0 always reads as zero. Software initializes R1–R31 before use.

Run the [testbench](tb/register_file_tb.sv) from the repository root with Icarus Verilog.

```sh
mkdir -p build
iverilog -g2012 -s register_file_tb -o build/register_file rtl/register_file.sv tb/register_file_tb.sv
(cd build && vvp register_file)
```

Expected output is `PASS: 8 register file cycles`. In `build/register_file.vcd`, both ports sample R5 at 65 ns while the write port updates it from 12 to 25. Both outputs show 12 after that edge and 25 after the next edge at 75 ns.

## Combinational ALU

The [ALU](rtl/alu.sv) implements 15 operations. Signed division truncates toward zero, so −7 divided by 2 gives −3 with remainder −1. A zero divisor or the pending ROL operation asserts `error` and returns zero. The future controller must suppress writeback on error.

Run the [testbench](tb/alu_tb.sv) with Icarus Verilog from the repository root.

```sh
mkdir -p build
PYTHONPATH=simulator python3 tb/alu_vectors.py > build/alu_vectors.txt
iverilog -g2012 -s alu_tb -o build/alu rtl/alu_pkg.sv rtl/alu.sv tb/alu_tb.sv
(cd build && vvp alu)
```

The [vector generator](tb/alu_vectors.py) uses the Python ISA model for normal results and explicit expectations for error cases. The testbench passed 1,816 checks across 15 operations and the reserved code. FPGA timing and area remain unmeasured.

## Hardware milestone

The next milestone is to implement a CPU subset in HDL and compare its instruction trace with the Python model. FPGA execution, memory-mapped buttons and LEDs, and the game are planned. The [decision log](docs/project/decisions.md) records the architecture tradeoffs, and the [progress log](docs/project/progress.md) tracks what has run.
