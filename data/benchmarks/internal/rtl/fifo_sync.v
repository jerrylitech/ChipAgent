module fifo_mem #(
    parameter WIDTH = 8,
    parameter DEPTH = 4
) (
    input  wire             clk,
    input  wire             wr_en,
    input  wire [1:0]       wr_addr,
    input  wire [WIDTH-1:0] din,
    input  wire [1:0]       rd_addr,
    output wire [WIDTH-1:0] dout
);
    reg [WIDTH-1:0] mem [0:DEPTH-1];

    always @(posedge clk) begin
        if (wr_en) mem[wr_addr] <= din;
    end

    assign dout = mem[rd_addr];
endmodule

module fifo_sync (
    input  wire       clk,
    input  wire       rst,
    input  wire       wr_en,
    input  wire       rd_en,
    input  wire [7:0] din,
    output wire [7:0] dout,
    output wire       full,
    output wire       empty
);
    reg [1:0] wr_ptr;
    reg [1:0] rd_ptr;
    reg [2:0] count;

    wire do_write = wr_en && !full;
    wire do_read = rd_en && !empty;

    assign full = (count == 3'd4);
    assign empty = (count == 3'd0);

    fifo_mem #(.WIDTH(8), .DEPTH(4)) u_mem (
        .clk(clk),
        .wr_en(do_write),
        .wr_addr(wr_ptr),
        .din(din),
        .rd_addr(rd_ptr),
        .dout(dout)
    );

    always @(posedge clk) begin
        if (rst) begin
            wr_ptr <= 2'd0;
            rd_ptr <= 2'd0;
            count <= 3'd0;
        end else begin
            if (do_write) wr_ptr <= wr_ptr + 2'd1;
            if (do_read) rd_ptr <= rd_ptr + 2'd1;
            case ({do_write, do_read})
                2'b10: count <= count + 3'd1;
                2'b01: count <= count - 3'd1;
                default: count <= count;
            endcase
        end
    end
endmodule
