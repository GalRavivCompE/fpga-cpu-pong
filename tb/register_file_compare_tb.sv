`timescale 1ns/1ps
module register_file_compare_tb;
    logic clk = 0;
    logic write_enable = 1;
    logic [4:0] sr1 = 0, sr2 = 0, dr = 5;
    logic [31:0] write_data = 12;
    wire [31:0] rising_a, rising_b, async_a, async_b, falling_a, falling_b;

    register_file rising (.sr1_data(rising_a), .sr2_data(rising_b), .*);
    register_file_async direct (.sr1_data(async_a), .sr2_data(async_b), .*);
    register_file_negedge falling (.sr1_data(falling_a), .sr2_data(falling_b), .*);
    always #5 clk = ~clk;

    // Each pair holds port 1 in the high word and port 2 in the low word.
    task automatic check_ports(input logic [63:0] rise, direct_read, fall);
        #1; // Sample after the current simulation time step has settled.
        if ({rising_a, rising_b} !== rise ||
            {async_a, async_b} !== direct_read ||
            {falling_a, falling_b} !== fall)
            $fatal(1, "At %0t rising=%h async=%h falling=%h", $time,
                   {rising_a, rising_b}, {async_a, async_b}, {falling_a, falling_b});
    endtask

    localparam logic [63:0] OLD_PAIR = {32'd12, 32'h8000_0001};
    localparam logic [63:0] NEW_PAIR = {32'd25, 32'h8000_0001};

    initial begin
        $dumpfile("compare.vcd");
        $dumpvars(0, register_file_compare_tb);
        @(posedge clk); // R5 = 12
        #1;
        dr = 31;
        write_data = 32'h8000_0001;
        @(posedge clk); // R31 initialized, both read addresses still zero
        check_ports(0, 0, 0);

        sr1 = 5;
        sr2 = 31;
        dr = 5;
        write_data = 25;
        check_ports(0, OLD_PAIR, 0);
        @(negedge clk);
        check_ports(0, OLD_PAIR, OLD_PAIR);
        @(posedge clk); // R5 changes while port 1 reads it
        check_ports(OLD_PAIR, NEW_PAIR, OLD_PAIR);
        @(negedge clk);
        check_ports(OLD_PAIR, NEW_PAIR, NEW_PAIR);
        write_enable = 0;
        write_data = 99;
        @(posedge clk);
        check_ports(NEW_PAIR, NEW_PAIR, NEW_PAIR);

        sr1 = 0;
        sr2 = 5;
        dr = 0;
        write_enable = 1;
        @(posedge clk);
        check_ports(25, 25, 25);
        sr1 = 5;
        sr2 = 0;
        @(posedge clk);
        check_ports({32'd25, 32'd0}, {32'd25, 32'd0}, {32'd25, 32'd0});
        $display("PASS: register file read timing, write enable and R0");
        $finish;
    end
endmodule
