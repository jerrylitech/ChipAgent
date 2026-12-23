# PDK liberty files

Place open PDK liberty files here before building the sandbox image:

```
rtlcodingagent/sandbox/pdk/nangate45/typical.lib
rtlcodingagent/sandbox/pdk/sky130/typical.lib
```

Sources: NangateOpenCellLibrary (nangate45) and sky130_fd_sc_hd typical-corner liberty from
the OpenROAD / OpenLane platform directories. They are not vendored to keep the repository
small; the Dockerfile copies this directory into `/opt/pdk/`.

> 中文版: [README.zh.md](README.zh.md)