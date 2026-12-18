`timescale 1ns/1ps
module alu_tb;
    logic [3:0] alu_op;
    logic [31:0] operand_a, operand_b, result, expected;
    logic error, expected_error;
    integer vectors, fields, checks;

    alu dut (.*);

    initial begin
        vectors = $fopen("alu_vectors.txt", "r");
        if (!vectors) $fatal(1, "Missing alu_vectors.txt");
        checks = 0;
        while (!$feof(vectors)) begin
            fields = $fscanf(vectors, "%h %h %h %h %h\n",
                             alu_op, operand_a, operand_b, expected, expected_error);
            if (fields != 5) $fatal(1, "Invalid vector after %0d checks", checks);
            #1;
            if (result !== expected || error !== expected_error)
                $fatal(1, "op=%h a=%h b=%h expected %h/%b got %h/%b",
                       alu_op, operand_a, operand_b, expected, expected_error, result, error);
            checks = checks + 1;
        end
        $fclose(vectors);
        if (checks == 0) $fatal(1, "Empty vector file");
        $display("PASS: %0d ALU checks", checks);
        $finish;
    end
endmodule
