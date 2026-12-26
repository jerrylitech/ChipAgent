module crc8_serial (
    input  wire       clk,
    input  wire       rst,
    input  wire       en,
    input  wire       din,
    output reg  [7:0] crc
);
    wire feedback = crc[7] ^ din;

    always @(posedge clk) begin
        if (rst) begin
            crc <= 8'h00;
        end else if (en) begin
            crc <= {crc[6:0], 1'b0} ^ (feedback ? 8'h07 : 8'h00);
        end
    end
endmodule
