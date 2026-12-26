module round_robin_arbiter (
    input  wire       clk,
    input  wire       rst,
    input  wire [3:0] req,
    output reg  [3:0] gnt
);
    reg [1:0] ptr;

    always @* begin
        gnt = 4'b0000;
        case (ptr)
            2'd0: begin
                if (req[0]) gnt = 4'b0001;
                else if (req[1]) gnt = 4'b0010;
                else if (req[2]) gnt = 4'b0100;
                else if (req[3]) gnt = 4'b1000;
            end
            2'd1: begin
                if (req[1]) gnt = 4'b0010;
                else if (req[2]) gnt = 4'b0100;
                else if (req[3]) gnt = 4'b1000;
                else if (req[0]) gnt = 4'b0001;
            end
            2'd2: begin
                if (req[2]) gnt = 4'b0100;
                else if (req[3]) gnt = 4'b1000;
                else if (req[0]) gnt = 4'b0001;
                else if (req[1]) gnt = 4'b0010;
            end
            default: begin
                if (req[3]) gnt = 4'b1000;
                else if (req[0]) gnt = 4'b0001;
                else if (req[1]) gnt = 4'b0010;
                else if (req[2]) gnt = 4'b0100;
            end
        endcase
    end

    always @(posedge clk) begin
        if (rst) begin
            ptr <= 2'd0;
        end else begin
            case (gnt)
                4'b0001: ptr <= 2'd1;
                4'b0010: ptr <= 2'd2;
                4'b0100: ptr <= 2'd3;
                4'b1000: ptr <= 2'd0;
                default: ptr <= ptr;
            endcase
        end
    end
endmodule
