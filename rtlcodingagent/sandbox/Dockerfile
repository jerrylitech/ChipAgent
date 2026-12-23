# EDA sandbox: open-source simulators + synthesis + STA, no commercial licenses.
# Build from the repository root:
#   docker build -f rtlcodingagent/sandbox/Dockerfile -t rtlcodingagent/sim:0.1 .
FROM ubuntu:24.04 AS sta-build
RUN apt-get update && apt-get install -y --no-install-recommends \
    cmake g++ git make libeigen3-dev tcl-dev ca-certificates && rm -rf /var/lib/apt/lists/*
RUN git clone --depth 1 https://github.com/The-OpenROAD-Project/OpenSTA /OpenSTA \
    && cmake -S /OpenSTA -B /OpenSTA/build -DCMAKE_BUILD_TYPE=Release \
    && cmake --build /OpenSTA/build -j"$(nproc)"

FROM ubuntu:24.04
RUN apt-get update && apt-get install -y --no-install-recommends \
    iverilog verilator yosys python3 python3-pip make tcl libeigen3-dev \
    && rm -rf /var/lib/apt/lists/*
RUN pip3 install --break-system-packages --no-cache-dir \
    cocotb==2.0.1 pytest==8.3.2 fastapi uvicorn httpx prometheus-client \
    opentelemetry-api opentelemetry-sdk opentelemetry-exporter-otlp-proto-http
COPY --from=sta-build /OpenSTA/build/sta /usr/local/bin/sta
COPY rtlcodingagent/sandbox/pdk/ /opt/pdk/
COPY rtlcodingagent/sandbox/server.py rtlcodingagent/sandbox/Makefile.cocotb /app/
COPY rtlcodingagent/telemetry/opentelemetry_tracing.py /app/rtlcodingagent/telemetry/
WORKDIR /app
EXPOSE 8080 9100
CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8080"]