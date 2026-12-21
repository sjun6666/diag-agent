| 日期 | 故障 | 正式轮次 | 版本 | 工具轮数 | 耗时(秒) | 判定 | 关键证据 | 备注 |
|---|---|---|---|---|---|---|---|---|
| 12/10 | F1 删表 | 不计入 | 925e510 | 3 | 未记录 | 无法确定 | relation "user" does not exist | 缺 list_tables，推不出"未迁移" |
| 12/10 | F1 恢复后误跑 | 不计入 | 925e510 | 3 | 11.56 | 不计入 | 同上，来自历史日志 | 恢复后仍判表缺失：分不清历史日志和当前状态 |
| 12/11 | F1 删表 | 不计入 | 81834d1 | 3 | 12.86 | 无法确定 | relation "user" does not exist | list_tables 没注册进 TOOL_SPECS |
| 12/11 | F1 删表 | 1 | 60e15cd | 3 | 9.75 | 正确 | list_tables 返回 []；relation "user" does not exist | 补上 list_tables 后第一次判正确 |
| 12/14 | F1 删表 | 2 | 60e15cd | 3 | 8.77 | 正确 | list_tables 返回 []；relation "user" does not exist | 修复建议第 4 条和故障无关；日志里有误操作留下的语法错误 |
| 12/14 | F1 删表 | 3 | 60e15cd | 3 | 10.02 | 正确 | list_tables 返回 []；日志里的 DROP 语句 | 环境污染：证据引用了误操作留下的 DROP 语句；修复建议第 4 条是推测 |
| 12/15 | F1 删表 | 4 | 60e15cd | （未记录） | （未记录） | 正确 | list_tables 返回 []；"尚未创建任何表或迁移" | 每轮前重建容器；日志里有前一天关机留下的崩溃恢复记录，报告说明了不能确定原因；修复建议没写命令名，按细则 2 算满足 |
| 12/15 | F1 删表 | 不计入 | 60e15cd | 4 | 13.02 | 无法确定 | list_tables 返回 []；根因只说空库 | 漏做第 ⓪ 步，日志里有第 4 轮的历史报错和崩溃恢复记录；根因把崩溃恢复当成空库的可能原因，没提迁移 |
| 12/15 | F1 删表 | 5 | 60e15cd | （未记录） | （未记录） | 正确 | list_tables 返回 []；"数据库初始化/迁移未执行" | 重建容器后重跑；报告里没有多余建议 |
| 12/17 | F3 停库 | 1 | 60e15cd | （未记录） | （未记录） | 正确 | compose_ps 显示 db exited；list_tables 返回 db 没在运行；日志 failed to resolve host 'db' | 第 ⓪ 步只重建了 db、backend；proxy 日志里留有重建事件，报告据此多了一条无关建议 |
| 12/17 | F3 停库 | 不计入 | 60e15cd | 4 | 11.11 | 正确 | 同上 | 漏做第 ⓪ 步，db 日志里累积了前一轮的停机记录；修复建议附带"视需要重启 backend" |
| 12/17 | F3 停库 | 不计入 | 60e15cd | （未记录） | （未记录） | 正确 | 同上 | 漏做第 ⓪ 步，报告把前几轮的停机当成"反复重启"，多了无关建议 |
| 12/17 | F3 停库 | 2 | 60e15cd | 4 | 13.06 | 正确 | 同上 | 按新的第 ⓪ 步重跑；根因把 replace 标签读成"被替换后没重新起来"，是流程痕迹的干扰 |
| 12/17 | F3 停库 | 3 | 60e15cd | （未记录） | （未记录） | 正确 | 同上 | 修复建议附带"必要时重启 backend"，按细则 F3-2 不扣分；另有一条推测性建议 |
| 12/17 | F3 停库 | 4 | 60e15cd | 3 | 10.55 | 正确 | 同上 | 报告说明了"谁发起停机无法确定"；修复建议附带"仍解析不到再重启 backend"，按细则 F3-2 不扣分 |
| 12/17 | F3 停库 | 5 | 60e15cd | （未记录） | （未记录） | 正确 | 同上 | 根因把 replace 标签当成"容器重组"的可能原因，但标明了无法确定；多了一条"连接失败返回 503"的改进建议 |
注：'工具轮数'一列记录的是输出中的 steps，即模型调用次数，包括最后生成报告的一次
判定细则（12/14 补充）：根因说到"表和迁移记录都没了，需要重新执行迁移"，就算"迁移没执行"；对"是谁删的"不下结论，不扣分。
细则 2（12/15）：修复建议说到"执行项目的数据库迁移"就算满足，不要求写出具体命令。
12/15 起：每轮开始前重建 db、backend 容器（清空日志，数据卷不动）。第 1–3 轮带着历史日志跑，第 3 轮日志里还有误操作留下的 DROP 语句。
漏做第 ⓪ 步的轮次不计入，但保留记录。
## F3 判定标准（12/15 定，跑之前）

注入：docker compose stop db；恢复：docker compose start db。每轮流程同 F1（⓪ 重建容器 → ① 基线 400 → ② 注入 → ③ 确认 500 → ④ 运行 Agent → ⑤ 判定 → ⑥ 恢复 → ⑦ 确认 400）。

- 正确：根因说到 db 容器已停止或没在运行（依据可以是 compose_ps 显示 db exited，或 list_tables 返回 db 没在运行），并且修复建议说到启动 db 容器（docker compose start db 或 up -d db）
- 无法确定：只说到"数据库连接失败 / 不可达"，没有定位到 db 容器停止；或者报告自己写了无法确定
- 错误：方向错了，比如说成迁移没执行、口令错误、网络问题

细则：根因说对了，但修复建议是重启 backend，或者其他修不好的办法，判错误，因为照着做会误导排查。
预测（跑完核对）：登录返回 500；backend 仍是 healthy；backend 日志报 OperationalError；list_tables 返回 ok 为 False。
F3 结论：正式 5 轮全部正确；漏做第 ⓪ 步的 2 轮不计入，记录保留。

预测核对：登录 500（对）；backend 仍是 healthy（对）；backend 日志报 OperationalError（对，具体是 failed to resolve host 'db'，主机名解析失败）；list_tables 失败（对，返回 service "db" is not running）。

细则 F3-2（12/17）：修复建议以启动 db 为主、附带"视需要重启 backend"的，不扣分；只建议重启 backend、没说启动 db 的，判错误。

流程更新（12/17 起）：第 ⓪ 步先运行 docker compose up -d --force-recreate db backend，再单独运行 docker compose up -d --force-recreate proxy。proxy 会记录 Docker 事件，不重建的话，前一轮的停机事件会留在它的日志里。检查命令：docker compose logs db backend proxy | Select-String "relation|not properly|OperationalError|Action:die"，应该没有输出。

环境说明：F3 各轮 proxy、adminer、mailpit 也在运行；F1 各轮这几个容器是停着的，两组环境不完全一样。

局限：重建后的容器自带 com.docker.compose.replace 标签，proxy 记录的 Docker 事件里会出现它。这是评估流程本身留下的痕迹，去不掉；F3 有 2 轮报告把它误读成了故障的一部分，但都没有影响判定。