module register_file_negedge (
    input  logic        clk,
    input  logic        write_enable,
    input  logic [4:0]  sr1, sr2, dr,
    input  logic [31:0] write_data,
    output logic [31:0] sr1_data, sr2_data
);
    logic [31:0] registers [1:31];

    // Sample both ports halfway through a 50% duty cycle clock.
    always_ff @(negedge clk) begin
        sr1_data <= (sr1 == 0) ? 32'b0 : registers[sr1];
        sr2_data <= (sr2 == 0) ? 32'b0 : registers[sr2];
    end

    always_ff @(posedge clk) begin
        if (write_enable && (dr != 0))
            registers[dr] <= write_data;
    end
endmodule
