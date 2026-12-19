package alu_pkg;
    // Internal decoder-to-ALU control. The ISA opcode occupies six bits.
    typedef enum logic [3:0] {
        ALU_ADD         = 4'b0000,
        ALU_SUB         = 4'b0001,
        ALU_MUL         = 4'b0010,
        ALU_DIV         = 4'b0011,
        ALU_MOD         = 4'b0100,
        ALU_AND         = 4'b0101,
        ALU_OR          = 4'b0110,
        ALU_XOR         = 4'b0111,
        ALU_NOT         = 4'b1000,
        ALU_LSHIFT      = 4'b1001,
        ALU_RSHIFT      = 4'b1010,
        ALU_RSHIFT_SIGN = 4'b1011,
        ALU_EQ          = 4'b1100,
        ALU_GT          = 4'b1101,
        ALU_UGT         = 4'b1110,
        ALU_ROL         = 4'b1111
    } alu_op_t;
endpackage
