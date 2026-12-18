module alu (
    input  logic [31:0] operand_a, operand_b,
    input  alu_pkg::alu_op_t alu_op,
    output logic [31:0] result,
    output logic error
);
    import alu_pkg::*;

    always_comb begin
        result = 32'b0;
        error = 1'b0;

        case (alu_op)
            ALU_ADD: result = operand_a + operand_b;
            ALU_SUB: result = operand_a - operand_b;
            ALU_MUL: result = operand_a * operand_b;
            ALU_DIV: begin
                if (operand_b == 0)
                    error = 1'b1;
                else
                    result = $signed(operand_a) / $signed(operand_b);
            end
            ALU_MOD: begin
                if (operand_b == 0)
                    error = 1'b1;
                else
                    result = $signed(operand_a) % $signed(operand_b);
            end
            ALU_AND: result = operand_a & operand_b;
            ALU_OR: result = operand_a | operand_b;
            ALU_XOR: result = operand_a ^ operand_b;
            ALU_NOT: result = ~operand_a;
            ALU_LSHIFT: result = operand_a << operand_b;
            ALU_RSHIFT: result = operand_a >> operand_b;
            ALU_RSHIFT_SIGN: result = $signed(operand_a) >>> operand_b;
            ALU_EQ: result = operand_a == operand_b;
            ALU_GT: result = $signed(operand_a) > $signed(operand_b);
            ALU_UGT: result = operand_a > operand_b;
            default: error = 1'b1;
        endcase
    end
endmodule
