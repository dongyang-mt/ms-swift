# ms-swift MUSA 运行说明

这份 fork 保留 upstream ms-swift 源码，同时提供一套最小的 MUSA 适配入口。

## 适用环境

- 镜像：`TrainingSuite:v2.1.6`
- 运行时：TorchMUSA，可正常导入 `torch_musa`
- 设备：容器内 `torch.musa.is_available()` 返回 `True`
- 依赖：musify 需要 `ahocorapy`

## 生成 MUSA 版源码

在仓库根目录执行：

```bash
python3 scripts/musa/musify_ms_swift.py --src .
```

默认输出到同级目录 `ms-swift_musa`，原始目录不修改。mapping 使用镜像内 TorchMUSA 自带的 5 份规则：

- `general.json`
- `include.json`
- `dnn-header.json`
- `dnn-naming.json`
- `extra.json`

## smoke 验证

```bash
bash examples/musa/trainingsuite_v216_smoke.sh
```

该脚本会完成三件事：

1. 检查 TorchMUSA 可用性；
2. 调用 musify 生成 MUSA 版源码；
3. 用生成后的源码导入 `swift`。

实际训练时，可以把生成目录放到 `PYTHONPATH` 前面：

```bash
PYTHONPATH=/path/to/ms-swift_musa:${PYTHONPATH:-} swift sft ...
```
