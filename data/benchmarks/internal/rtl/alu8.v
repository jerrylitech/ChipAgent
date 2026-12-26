module alu8 (
    input  wire [7:0] a,
    input  wire [7:0] b,
    input  wire [2:0] op,
    output reg  [7:0] y,
    output reg        carry,
    output reg        zero
);
    reg [8:0] wide;

    always @* begin
        y = 8'd0;
        carry = 1'b0;
        wide = 9'd0;
        case (op)
            3'd0: begin
                wide = {1'b0, a} + {1'b0, b};
                y = wide[7:0];
                carry = wide[8];
            end
            3'd1: begin
                wide = {1'b0, a} - {1'b0, b};
                y = wide[7:0];
                carry = wide[8];
            end
            3'd2: y = a & b;
            3'd3: y = a | b;
            3'd4: y = a ^ b;
            3'd5: y = a << b[2:0];
            3'd6: y = a >> b[2:0];
            default: y = a;
        endcase
        zero = (y == 8'd0);
    end
endmodule
