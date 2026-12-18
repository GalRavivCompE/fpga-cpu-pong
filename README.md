# Custom 32-bit ISA and CPU Simulator

I designed a 32-bit instruction set architecture (ISA) to learn how a CPU executes software, from the bits that encode an instruction to the register or memory location it changes. The Python assembler and simulator support all 30 instructions. My hardware goal is to run a game such as Pong on an FPGA, with the game logic written in my assembly language.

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

### Compare read timing

The [comparison testbench](tb/register_file_compare_tb.sv) drives three implementations with identical inputs. All three write on the rising edge. With R5 selected on port 1, the test writes 25 over 12 at 25 ns.

| Read implementation | After 25 ns rising edge | After 30 ns falling edge | After 35 ns rising edge |
| --- | ---: | ---: | ---: |
| [Rising edge](rtl/register_file.sv) | 12 | 12 | 25 |
| [Combinational](rtl/register_file_async.sv) | 25 | 25 | 25 |
| [Falling edge](rtl/register_file_negedge.sv) | 12 | 25 | 25 |

```sh
mkdir -p build
iverilog -g2012 -s register_file_compare_tb -o build/compare rtl/register_file*.sv tb/register_file_compare_tb.sv
(cd build && vvp compare)
```

Inspect `build/compare.vcd` for the three outputs. These timestamps come from the testbench clock. A falling-edge read gives logic feeding the next rising edge roughly half a period at 50% duty cycle. FPGA resource use and achievable clock frequency still need measurement.

## Hardware milestone

The next milestone is to implement a CPU subset in HDL and compare its instruction trace with the Python model. FPGA execution, memory-mapped buttons and LEDs, and the game are planned. The [decision log](docs/project/decisions.md) records the architecture tradeoffs, and the [progress log](docs/project/progress.md) tracks what has run.
