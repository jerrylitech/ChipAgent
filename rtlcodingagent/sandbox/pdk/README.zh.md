> English: [README.md](README.md)

# PDK liberty 文件

构建沙盒镜像前，把开源 PDK liberty 文件放到这里：

```
rtlcodingagent/sandbox/pdk/nangate45/typical.lib
rtlcodingagent/sandbox/pdk/sky130/typical.lib
```

来源：OpenROAD / OpenLane 平台目录中的 NangateOpenCellLibrary（nangate45）与
sky130_fd_sc_hd typical corner liberty。为保持仓库轻量不 vendor；Dockerfile 会把本目录
拷贝进镜像 `/opt/pdk/`。