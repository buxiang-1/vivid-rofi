# Vivid Rofi

在 Hyprland + HyDE 中，让 Win+A 应用搜索菜单显示当前屏幕的 Vivid 实时壁纸。关闭 Vivid 后恢复 HyDE 原生菜单。搜索 **Vivid Wallpaper** 并回车即可切换开关，不添加开机自启。

## 效果预览

按 **Win + A** 打开应用搜索。菜单背景随当前屏幕的 Vivid 壁纸实时更新，右侧渐暗以便阅读应用名称。下图为实机静态截图，使用示例应用列表。

| 场景壁纸 · [阮梅 闻芳](https://steamcommunity.com/sharedfiles/filedetails/?id=3132637397) | 网页壁纸 · [图鲸鲸](https://steamcommunity.com/sharedfiles/filedetails/?id=3820189840) |
| :---: | :---: |
| ![场景壁纸铺满 Rofi 菜单，右侧选中 Vivid Wallpaper](docs/images/scene.webp) | ![带有时钟的网页壁纸显示在 Rofi 应用列表后方](docs/images/web.webp) |

点击图片可查看大图。壁纸及图标归各自权利人所有，不随项目分发原始壁纸。

## 环境

针对 Hyprland 0.57 Lua、HyDE `style_1`、Wayland Rofi 2.1 和 [Vivid v1.0.12](https://github.com/ayasa520/Vivid/releases/tag/v1.0.12) 开发。需预先安装 Vivid Flatpak 及官方 `~/.local/bin/vivid-layer-shell-consumer`。依赖 Python 3（支持 pidfd）、curl、flock、notify-send、Git、CMake、Ninja、pkg-config、C 编译器及 Vivid layer-shell 依赖（Wayland、wayland-protocols、EGL、GLES、json-c）。

## 构建和安装

```sh
./build.sh  # 或 ./build.sh /path/to/Vivid 使用已有的上游源码仓库
```

以下命令会覆盖同名文件，请先备份。无需 sudo。

```sh
base="$HOME/.local/lib/vivid-rofi"
mkdir -p "$base" "$HOME/.local/bin" "$HOME/.local/share/applications"
install -m755 launcher.py plain-launcher build/preview "$base/"
install -m755 vivid-start vivid-rofi "$HOME/.local/bin/"
cat > "$HOME/.local/share/applications/io.github.ayasa520.Vivid.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Vivid Wallpaper
Exec="$HOME/.local/bin/vivid-start" --toggle
Icon=io.github.ayasa520.Vivid
Terminal=false
Categories=Utility;
DESKTOP
```

在 `~/.config/hypr/hyprland.lua` 中替换原有 Win+A 绑定，不要重复添加：

```lua
hl.bind("SUPER + A", hl.dsp.exec_cmd("pkill -x rofi || " .. os.getenv("HOME") .. "/.local/bin/vivid-rofi"), { description = "application finder" })
```

执行 `hyprctl reload`。首次使用需在 Vivid 中选择壁纸。`vivid-start --stop` 可关闭壁纸；在 `~/.local/lib/vivid-rofi/` 创建 `disabled` 空文件可单独停用菜单预览。

## NVIDIA 混合显卡（可选）

如果 Vivid 已选用 NVIDIA 渲染，但桌面消费端运行在核显上，可执行 `mkdir -p ~/.config/vivid-rofi && touch ~/.config/vivid-rofi/nvidia`，再关闭并重新开启 Vivid。需要 NVIDIA 的 EGL vendor 文件 `/usr/share/glvnd/egl_vendor.d/10_nvidia.json`。仅桌面消费端和预览启用 PRIME，可能增加功耗。删除该标记文件并重新开启 Vivid 即可恢复默认路径。不要单独强制预览走独显，两端的缓冲区格式可能不兼容。

## 限制与许可

菜单固定 1198×628 逻辑像素，实时预览默认跟随源帧率，最高取显示器刷新率和 180 FPS 中的较低值，单次最长 120 秒。可用环境变量 `VIVID_ROFI_FPS=60` 调整上限（15–240，仍受显示器刷新率限制）。预览期间 Vivid 可能暂时多显示一个输出，关闭菜单后再调整显示器设置。见 [实现说明](NOTES.md)。手动测试脚本需 Pillow 和 grim，会短暂开启测试菜单并比较菜单区域像素；正常启动不截图。

非官方集成。`preview.patch` 修改上游 Vivid 的 layer-shell 消费端，基准提交见 `version`。遵循上游 GPL v2，见 [LICENSE](LICENSE)。不含壁纸资源。
