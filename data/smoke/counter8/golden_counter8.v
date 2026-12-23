// Golden patch for the smoke counter task (data/smoke/counter8/task.json):
// 8-bit up counter, synchronous active-high reset, count enable, wrap at 256.
module counter8 (
    input  wire       clk,
    input  wire       rst,
    input  wire       en,
    output reg  [7:0] count
);
    always @(posedge clk) begin
        if (rst)
            count <= 8'd0;
        else if (en)
            count <= count + 8'd1;
    end
endmodule
