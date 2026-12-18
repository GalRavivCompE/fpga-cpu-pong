`timescale 1ns/1ps
module register_file_tb;
    logic clk = 0;
    logic write_enable;
    logic [4:0] sr1, sr2, dr;
    logic [31:0] write_data, sr1_data, sr2_data;

    register_file dut (.*);
    always #5 clk = ~clk;

    // Drive halfway between rising edges. Sample after nonblocking updates.
    task automatic cycle(input logic [4:0] a, b,
                         input logic enable, input logic [4:0] dest,
                         input logic [31:0] data, expected_a, expected_b);
        @(negedge clk);
        sr1 = a;
        sr2 = b;
        write_enable = enable;
        dr = dest;
        write_data = data;
        @(posedge clk);
        #1;
        if (sr1_data !== expected_a || sr2_data !== expected_b)
            $fatal(1, "R%0d/R%0d expected %h/%h, got %h/%h",
                   a, b, expected_a, expected_b, sr1_data, sr2_data);
    endtask

    initial begin
        $dumpfile("register_file.vcd");
        $dumpvars(0, register_file_tb);
        // Read only initialized registers. R0 is always available.
        cycle(0, 0, 1, 5, 12, 0, 0);
        cycle(0, 5, 1, 31, 32'h8000_0001, 0, 12);
        cycle(31, 0, 1, 0, 99, 32'h8000_0001, 0);
        cycle(5, 31, 0, 5, 99, 12, 32'h8000_0001);
        cycle(0, 0, 0, 0, 0, 0, 0);
        // Both ports see 12 on the write edge, then 25 one edge later.
        cycle(5, 5, 1, 5, 25, 12, 12);
        cycle(5, 5, 0, 5, 99, 25, 25);
        cycle(5, 0, 0, 0, 0, 25, 0);
        $display("PASS: 8 register file cycles");
        $finish;
    end
endmodule
