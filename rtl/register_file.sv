module register_file (
    input  logic        clk,
    input  logic        write_enable,
    input  logic [4:0]  sr1, sr2, dr,
    input  logic [31:0] write_data,
    output logic [31:0] sr1_data, sr2_data
);
    logic [31:0] registers [1:31];

    // Both ports sample the pre-write values on each rising edge.
    always_ff @(posedge clk) begin
        if (sr1 == 0)
            sr1_data <= 0;
        else
            sr1_data <= registers[sr1];

        if (sr2 == 0)
            sr2_data <= 0;
        else
            sr2_data <= registers[sr2];

        if (write_enable && (dr != 0))
            registers[dr] <= write_data;
    end
endmodule
