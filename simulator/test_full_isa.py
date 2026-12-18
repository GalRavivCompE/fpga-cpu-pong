"""Exercise ISA results and fault behavior through assembly and execution."""

import unittest

from assembler import assemble
from cpu import CPU


class FullISATests(unittest.TestCase):
    def test_fixed_register_fields(self):
        examples = {
            "SET_LOW R1, 7": 0x0421_0007,
            "SET_HIGH R2, 1": 0x0842_0001,
            "ADD_CONST R3, R1, 2048": 0x2461_0800,
            "WRITE R3, [R2]": 0x8802_1800,
            "CALL R2, R7": 0xCCE2_0000,
            "LEAP R7": 0xC807_0000,
            "COUNT R7": 0xD0E0_0000,
            "IF_EQ R1, R2, 2049": 0xA021_1001,
        }
        for source, expected in examples.items():
            with self.subTest(source=source):
                self.assertEqual(assemble(source), [expected])

        # A false comparison skips 2049 instructions, crossing the split.
        cpu = CPU([0xA021_1001] + [0xD800_0000] * 2049 + [0xD400_0000])
        cpu.write_reg(1, 1)
        cpu.step()
        self.assertEqual(cpu.pc, 4 * 2050)

    def test_distinct_target_and_link(self):
        cpu = CPU(assemble("SET_LOW R2, 12\nCALL R2, R7\nHALT\nLEAP R7"))
        cpu.run()
        self.assertEqual(cpu.read_reg(2), 12)
        self.assertEqual(cpu.read_reg(7), 8)
        self.assertEqual(cpu.pc, 8)

    def test_arithmetic_and_bits(self):
        cases = [
            ("SUB", 1, 2, 0xFFFF_FFFF),
            ("MUL", 0x8000_0001, 2, 2),
            ("DIV", -7, 2, -3),
            ("DIV", 7, -2, -3),
            ("DIV", -7, -2, 3),
            ("DIV", -0x8000_0000, -1, 0x8000_0000),
            ("MOD", -7, 2, -1),
            ("MOD", 7, -2, 1),
            ("MOD", -0x8000_0000, -1, 0),
            ("AND", 0xF0, 0x5A, 0x50),
            ("OR", 0xF0, 0x5A, 0xFA),
            ("XOR", 0xF0, 0x5A, 0xAA),
            ("LSHIFT", 0x8000_0001, 1, 2),
            ("LSHIFT", 1, -1, 0),
            ("RSHIFT", 0x8000_0000, 1, 0x4000_0000),
            ("RSHIFT", 0x8000_0000, 32, 0),
            ("RSHIFT_SIGN", 0x8000_0000, 1, 0xC000_0000),
            ("RSHIFT_SIGN", 0x8000_0000, 32, -1),
            ("RSHIFT_SIGN", 7, -1, 0),
        ]
        for opcode, left, right, expected in cases:
            with self.subTest(opcode=opcode, left=left, right=right):
                cpu = CPU(assemble(f"{opcode} R31, R31, R2\nHALT"))
                cpu.write_reg(31, left)
                cpu.write_reg(2, right)
                cpu.run()
                self.assertEqual(cpu.read_reg(31), expected & 0xFFFF_FFFF)

    def test_not_and_set_high(self):
        cpu = CPU(assemble("SET_LOW R1, 0x1234\nSET_HIGH R1, 0xFFFF\n"
                           "NOT R2, R1\nHALT"))
        cpu.run()
        self.assertEqual(cpu.read_reg(1), 0xFFFF_1234)
        self.assertEqual(cpu.read_reg(2), 0x0000_EDCB)

    def test_conditions(self):
        cases = [
            ("IF_NE", 3, 3, False), ("IF_NE", 3, 5, True),
            ("IF_GT", -1, 1, False), ("IF_GT", 1, -1, True),
            ("IF_UGT", -1, 1, True), ("IF_UGT", 1, -1, False),
        ]
        for opcode, left, right, condition in cases:
            with self.subTest(opcode=opcode, left=left, right=right):
                cpu = CPU(assemble(f"{opcode} R1, R2, 1\nFAIL\nHALT"))
                cpu.write_reg(1, left)
                cpu.write_reg(2, right)
                cpu.run()
                self.assertEqual(cpu.failed, condition)
                self.assertEqual(cpu.pc, 4 if condition else 8)
                self.assertIsNone(cpu.fault)

    def test_call_return_and_count(self):
        cpu = CPU(assemble("SET_LOW R1, 12\nCALL R1, R1\nHALT\n"
                           "COUNT R2\nLEAP R1"))
        cpu.run()
        self.assertEqual(cpu.read_reg(1), 8)
        self.assertEqual(cpu.read_reg(2), 12)
        self.assertEqual(cpu.pc, 8)

    def test_faults_preserve_destination_and_stop(self):
        for source, message in [
            ("DIV R3, R1, R0", "division by zero"),
            ("MOD R3, R1, R0", "division by zero"),
            ("CALL R1, R3", "invalid instruction address"),
            ("LEAP R1", "invalid instruction address"),
        ]:
            with self.subTest(source=source):
                cpu = CPU(assemble(source))
                cpu.write_reg(1, 3)
                cpu.write_reg(3, 42)
                with self.assertRaisesRegex((ValueError, RuntimeError), message):
                    cpu.step()
                self.assertEqual(cpu.read_reg(3), 42)
                self.assertEqual(cpu.pc, 0)
                self.assertTrue(cpu.halted)
                self.assertFalse(cpu.failed)
                self.assertIn(message, cpu.fault)

    def test_invalid_opcode_and_reserved_bits(self):
        for word in (0, 0xCC00_0001, 0xD000_0001, 0xD800_0001):
            with self.subTest(word=word):
                cpu = CPU([word])
                with self.assertRaises(ValueError):
                    cpu.step()
                self.assertTrue(cpu.halted)
                self.assertIsNotNone(cpu.fault)
