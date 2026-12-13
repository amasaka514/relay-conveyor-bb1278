# RELAY / 04 · 双路包裹分拣线

打开 01_project/Relay.blend，在顶栏 Scene 菜单切换 S01、S02、S03。使用 Blender 5.0.0，数字键盘 0 可切换相机视图。观看顺序以 shotlist.csv 为准。成片为 07_output/Relay.mp4，静音，20 秒，24 fps，共 480 帧。07_output/Contact.png 从上至下每行一镜，从左至右是首、中、尾帧。

## 重建

从项目根目录运行 PowerShell。请在副本执行，重建会覆盖同名工程、缓存和输出。

~~~powershell
pwsh -NoProfile -File ./05_edit/produce.ps1
~~~

脚本默认使用 E:/tools/blender-5.0.0-windows-x64/blender.exe 和 D:/hermes/tools/ffmpeg-9.0.1-win32-x64/bin/ffmpeg.exe。异机可追加 -Blender 和 -FFmpeg 指定完整程序路径，ffprobe 与 ffmpeg 同目录。仅重建工程并烘焙、自检可用下方命令。若需同时渲染，在末尾追加双横线和 --render。

~~~powershell
& 'E:/tools/blender-5.0.0-windows-x64/blender.exe' -b --factory-startup --python-exit-code 1 --python ./01_project/build.py
~~~

脚本参数放在 Blender 分隔符 -- 后。--reuse 从磁盘重开并核验已有工程。--reuse --render --resume 跳过现存序列帧，异常退出时请先确认末帧可读。--reuse --proof 输出三张中帧低采样核对图。05_edit/assemble.ps1 检查序列并生成小样、联系表和母版。只使用 FFmpeg 拼接与编码，无外部后期工程。渲染优先 OptiX，无可用 OptiX 设备时脚本使用 CPU。原生工程的输出路径均相对工程文件。

## 分镜

1. S01 的 1–72 帧环绕整机，四件纸箱在带面上待机。
2. S02 的 1–336 帧为一次连续拍摄。第 10 帧后输送带启动，红色扫描线依次扫过四件运单。橙色 A 件在近端下线，青色 B 件通过第一站后在远端下线。两套推杆交错动作，四件货物最终在两槽各叠两件。
3. S03 的 320–391 帧从末件条码拉远至两槽，独立仿真从第 1 帧预滚，选用稳定后的结果段。它是末态换角度展示，起点与长镜头末尾的静止阶段重叠。

## 物理与编辑

Parcel 为质量 1 kg 的主动盒形刚体，无运动关键帧。Surface velocity 为沿 X 移动的长被动碰撞面，摩擦带动物体。带面视觉标记和辊筒按相同位移及辊径驱动。推杆由 Diverter 被动刚体关键帧驱动，ACTUATORS 双骨架复制推板位置并带动三根导轴。两槽底板和四壁为静态被动刚体。刚体世界每帧 12 子步，20 次求解迭代。脚本和 Cycles 的种子为 6387，刚体采用固定初值和创建顺序。跨平台重新求解可能有浮点差异，原烘焙可用于还原交付状态。

原生 Bullet 点缓存随主工程保存在磁盘，打开无需另行链接。03_cache/Simulation.blend 是添加外观、灯光和摄影前保存的独立仿真快照，含三场景的原生烘焙。Blender 5.0.0 在本机直接切换刚体 use_disk_cache 时崩溃，因此未使用外置 .bphys。03_cache/S0*.json 以帧、包裹编号、行优先 4×4 世界矩阵排列，保留六位小数，只用于复核，不参与动画驱动。verify.json 每条依次为缓存信息、是否烘焙、重开后逐帧比对是否一致。修改碰撞体或时序后须重新烘焙，也可直接调整生成脚本参数重建。04_render/ 原始序列单独交付，不入 Git。

## 简化范围

- 读码、指示灯和分流时序按预设类别同步，不执行条码识别或控制器逻辑。输送带的回程、传动与气缸内部采用外观表现。碰撞面只覆盖作业需要的物理构件，圆角、包装贴纸等为视觉细节。
- 透明观察窗采用带颜色的低不透明度表面，未求解厚玻璃折射。刚体无纸箱压缩或胶带形变。演示不作为设备制造依据。
- 08_preview 中 compare 图左为正式中帧，右为同机位 4 采样图。逐镜小样为 960×540，目标码率 850 kb/s。
